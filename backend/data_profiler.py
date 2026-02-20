"""
Data Profiler Module
Analyzes Snowflake tables to understand column types, statistics, and suggest target columns.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from snowflake.snowpark import Session


@dataclass
class ColumnProfile:
    """Profile information for a single column."""
    name: str
    data_type: str
    inferred_type: str  # numeric, categorical, datetime, text, binary
    null_count: int
    null_percentage: float
    distinct_count: int
    cardinality_ratio: float
    sample_values: List
    is_potential_target: bool = False
    target_relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TableProfile:
    """Complete profile of a table."""
    database: str
    schema: str
    table: str
    row_count: int
    column_count: int
    columns: Dict[str, ColumnProfile]
    suggested_targets: List[str]
    problem_type: Optional[str] = None  # classification or regression
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'database': self.database,
            'schema': self.schema,
            'table': self.table,
            'row_count': self.row_count,
            'column_count': self.column_count,
            'columns': {k: v.to_dict() for k, v in self.columns.items()},
            'suggested_targets': self.suggested_targets,
            'problem_type': self.problem_type
        }


class DataProfiler:
    """Profiles Snowflake tables for feature selection."""
    
    # Keywords that suggest a column might be a target
    TARGET_KEYWORDS = {
        'classification': ['churn', 'fraud', 'default', 'target', 'label', 'class', 
                          'outcome', 'result', 'status', 'flag', 'indicator', 'is_',
                          'has_', 'converted', 'purchased', 'clicked', 'churned'],
        'regression': ['price', 'amount', 'revenue', 'sales', 'score', 'rating',
                      'value', 'cost', 'income', 'salary', 'age', 'duration',
                      'count', 'quantity', 'total']
    }
    
    # Keywords that suggest a column is NOT a good feature
    EXCLUDE_KEYWORDS = ['id', 'key', 'uuid', 'guid', 'timestamp', 'created', 
                        'updated', 'modified', 'date', 'time', 'name', 'email',
                        'phone', 'address', 'comment', 'note', 'description']
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_tables(self, database: str, schema: str) -> List[str]:
        """Get list of tables in a schema."""
        try:
            tables_df = self.session.sql(
                f"SHOW TABLES IN {database}.{schema}"
            ).collect()
            return [row['name'] for row in tables_df]
        except Exception as e:
            return []
    
    def get_databases(self) -> List[str]:
        """Get list of accessible databases."""
        try:
            dbs = self.session.sql("SHOW DATABASES").collect()
            return [row['name'] for row in dbs]
        except Exception as e:
            return []
    
    def get_schemas(self, database: str) -> List[str]:
        """Get list of schemas in a database."""
        try:
            schemas = self.session.sql(f"SHOW SCHEMAS IN {database}").collect()
            return [row['name'] for row in schemas]
        except Exception as e:
            return []
    
    def profile_table(self, database: str, schema: str, table: str, 
                     sample_size: int = 10000) -> TableProfile:
        """Generate a complete profile of a table."""
        full_name = f"{database}.{schema}.{table}"
        
        # Get table schema
        desc_df = self.session.sql(f"DESCRIBE TABLE {full_name}").collect()
        
        # Get row count
        count_result = self.session.sql(f"SELECT COUNT(*) as cnt FROM {full_name}").collect()
        row_count = count_result[0]['CNT']
        
        # Sample data for profiling
        if row_count > sample_size:
            sample_df = self.session.table(full_name).sample(n=sample_size).to_pandas()
        else:
            sample_df = self.session.table(full_name).to_pandas()
        
        # Profile each column
        columns = {}
        for row in desc_df:
            col_name = row['name']
            col_type = row['type']
            
            profile = self._profile_column(col_name, col_type, sample_df, row_count)
            columns[col_name] = profile
        
        return TableProfile(
            database=database,
            schema=schema,
            table=table,
            row_count=row_count,
            column_count=len(columns),
            columns=columns,
            suggested_targets=[]
        )
    
    def _profile_column(self, name: str, data_type: str, df: pd.DataFrame, 
                       total_rows: int) -> ColumnProfile:
        """Profile a single column."""
        # Handle case sensitivity in column names
        col_data = None
        for col in df.columns:
            if col.upper() == name.upper():
                col_data = df[col]
                break
        
        if col_data is None:
            # Column not found, return default profile
            return ColumnProfile(
                name=name,
                data_type=data_type,
                inferred_type='unknown',
                null_count=0,
                null_percentage=0.0,
                distinct_count=0,
                cardinality_ratio=0.0,
                sample_values=[]
            )
        
        null_count = col_data.isna().sum()
        null_pct = null_count / len(col_data) * 100 if len(col_data) > 0 else 0
        distinct_count = col_data.nunique()
        cardinality = distinct_count / len(col_data) if len(col_data) > 0 else 0
        
        # Infer semantic type
        inferred_type = self._infer_type(col_data, data_type, cardinality)
        
        # Get sample values
        non_null = col_data.dropna()
        sample_values = []
        if len(non_null) > 0:
            samples = non_null.head(5).tolist()
            # Convert to JSON-serializable types
            for s in samples:
                if pd.isna(s):
                    continue
                elif isinstance(s, (np.integer, np.floating)):
                    sample_values.append(float(s))
                elif isinstance(s, (np.bool_)):
                    sample_values.append(bool(s))
                else:
                    sample_values.append(str(s))
        
        return ColumnProfile(
            name=name,
            data_type=data_type,
            inferred_type=inferred_type,
            null_count=int(null_count),
            null_percentage=round(null_pct, 2),
            distinct_count=int(distinct_count),
            cardinality_ratio=round(cardinality, 4),
            sample_values=sample_values
        )
    
    def _infer_type(self, col_data: pd.Series, sql_type: str, cardinality: float) -> str:
        """Infer the semantic type of a column."""
        sql_type_upper = sql_type.upper()
        
        # Check SQL type first
        if any(t in sql_type_upper for t in ['INT', 'FLOAT', 'DOUBLE', 'DECIMAL', 'NUMBER', 'NUMERIC']):
            # Low cardinality numeric might be categorical
            if cardinality < 0.05 and col_data.nunique() <= 20:
                return 'binary' if col_data.nunique() == 2 else 'categorical'
            return 'numeric'
        
        if any(t in sql_type_upper for t in ['DATE', 'TIME', 'TIMESTAMP']):
            return 'datetime'
        
        if any(t in sql_type_upper for t in ['BOOL']):
            return 'binary'
        
        if any(t in sql_type_upper for t in ['VARCHAR', 'STRING', 'TEXT', 'CHAR']):
            # Check if it's actually categorical
            if cardinality < 0.1 and col_data.nunique() <= 50:
                return 'binary' if col_data.nunique() == 2 else 'categorical'
            return 'text'
        
        return 'unknown'
    
    def suggest_target(self, profile: TableProfile, user_goal: str) -> Tuple[List[str], str]:
        """
        Suggest target columns based on user's goal description.
        Returns (suggested_columns, inferred_problem_type)
        """
        goal_lower = user_goal.lower()
        
        # Determine problem type from goal
        classification_signals = ['predict', 'classify', 'churn', 'fraud', 'default',
                                 'detect', 'identify', 'will', 'whether', 'if',
                                 'binary', 'class', 'category', 'yes/no', 'true/false']
        regression_signals = ['forecast', 'estimate', 'how much', 'how many', 
                             'price', 'revenue', 'sales', 'amount', 'value',
                             'continuous', 'numeric', 'predict the']
        
        is_classification = any(s in goal_lower for s in classification_signals)
        is_regression = any(s in goal_lower for s in regression_signals)
        
        if is_classification and not is_regression:
            problem_type = 'classification'
        elif is_regression and not is_classification:
            problem_type = 'regression'
        else:
            # Default to classification if unclear
            problem_type = 'classification'
        
        # Score each column as potential target
        candidates = []
        keywords = self.TARGET_KEYWORDS[problem_type]
        
        for col_name, col_profile in profile.columns.items():
            score = 0.0
            col_lower = col_name.lower()
            
            # Check for keyword matches
            for keyword in keywords:
                if keyword in col_lower:
                    score += 2.0
            
            # Penalize excluded columns
            for exclude in self.EXCLUDE_KEYWORDS:
                if exclude in col_lower:
                    score -= 3.0
            
            # Type-based scoring
            if problem_type == 'classification':
                if col_profile.inferred_type == 'binary':
                    score += 3.0
                elif col_profile.inferred_type == 'categorical' and col_profile.distinct_count <= 10:
                    score += 2.0
            else:  # regression
                if col_profile.inferred_type == 'numeric':
                    score += 2.0
                    # Prefer columns with reasonable variance
                    if col_profile.cardinality_ratio > 0.1:
                        score += 1.0
            
            # Penalize high null percentage
            if col_profile.null_percentage > 50:
                score -= 2.0
            
            # Check if goal mentions this column
            if col_lower in goal_lower or col_lower.replace('_', ' ') in goal_lower:
                score += 5.0
            
            col_profile.target_relevance_score = score
            if score > 0:
                candidates.append((col_name, score))
        
        # Sort by score
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Return top 3 suggestions
        suggested = [c[0] for c in candidates[:3]]
        
        return suggested, problem_type
    
    def get_feature_columns(self, profile: TableProfile, target_column: str) -> List[str]:
        """Get columns suitable for use as features (excluding target and IDs)."""
        features = []
        
        for col_name, col_profile in profile.columns.items():
            # Skip target
            if col_name.upper() == target_column.upper():
                continue
            
            col_lower = col_name.lower()
            
            # Skip ID-like columns
            if any(excl in col_lower for excl in ['id', 'key', 'uuid', 'guid']):
                if col_profile.cardinality_ratio > 0.9:  # High cardinality = likely ID
                    continue
            
            # Skip datetime columns (often not useful as-is)
            if col_profile.inferred_type == 'datetime':
                continue
            
            # Skip text columns with high cardinality
            if col_profile.inferred_type == 'text' and col_profile.cardinality_ratio > 0.5:
                continue
            
            # Skip columns with too many nulls
            if col_profile.null_percentage > 80:
                continue
            
            features.append(col_name)
        
        return features
