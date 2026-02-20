"""
Flask REST API for Automated Feature Selection
"""

import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from snowpark_session import create_snowpark_session
from data_profiler import DataProfiler, TableProfile
from feature_selector import FeatureSelector

# Determine static folder (for SPCS deployment)
STATIC_FOLDER = os.path.join(os.path.dirname(__file__), 'static')
if os.path.exists(STATIC_FOLDER):
    app = Flask(__name__, static_folder=STATIC_FOLDER, static_url_path='')
else:
    app = Flask(__name__)
CORS(app)

# Global session (lazy initialization)
_session = None
_profiler = None


def get_session():
    """Get or create Snowpark session."""
    global _session
    if _session is None:
        connection_name = os.environ.get('SNOWFLAKE_CONNECTION_NAME')
        _session = create_snowpark_session(connection_name)
    return _session


def get_profiler():
    """Get or create data profiler."""
    global _profiler
    if _profiler is None:
        _profiler = DataProfiler(get_session())
    return _profiler


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'})


@app.route('/api/connection/test', methods=['POST'])
def test_connection():
    """Test Snowflake connection."""
    try:
        session = get_session()
        return jsonify({
            'success': True,
            'account': session.get_current_account(),
            'user': session.get_current_user(),
            'role': session.get_current_role(),
            'warehouse': session.get_current_warehouse()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/databases', methods=['GET'])
def list_databases():
    """List available databases."""
    try:
        profiler = get_profiler()
        databases = profiler.get_databases()
        return jsonify({'databases': databases})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/schemas/<database>', methods=['GET'])
def list_schemas(database: str):
    """List schemas in a database."""
    try:
        profiler = get_profiler()
        schemas = profiler.get_schemas(database)
        return jsonify({'schemas': schemas})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tables/<database>/<schema>', methods=['GET'])
def list_tables(database: str, schema: str):
    """List tables in a schema."""
    try:
        profiler = get_profiler()
        tables = profiler.get_tables(database, schema)
        return jsonify({'tables': tables})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/semantic-views/<database>/<schema>', methods=['GET'])
def list_semantic_views(database: str, schema: str):
    """List semantic views in a schema."""
    try:
        session = get_session()
        query = f"SHOW SEMANTIC VIEWS IN {database}.{schema}"
        result = session.sql(query).collect()
        
        semantic_views = []
        for row in result:
            semantic_views.append({
                'name': row['name'],
                'created_on': str(row['created_on']) if 'created_on' in row.as_dict() else None,
                'comment': row['comment'] if 'comment' in row.as_dict() else None
            })
        
        return jsonify({'semantic_views': semantic_views})
    except Exception as e:
        # If no semantic views exist or feature not available, return empty list
        if 'does not exist' in str(e).lower() or 'invalid' in str(e).lower():
            return jsonify({'semantic_views': []})
        return jsonify({'error': str(e)}), 500


@app.route('/api/columns', methods=['POST'])
def get_columns():
    """Get columns from tables or semantic view."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        tables = data.get('tables', [])
        semantic_view = data.get('semantic_view')
        
        if not all([database, schema]):
            return jsonify({'error': 'database and schema are required'}), 400
        
        session = get_session()
        columns = []
        
        if semantic_view:
            # Get columns from semantic view definition
            try:
                query = f"DESCRIBE SEMANTIC VIEW {database}.{schema}.{semantic_view}"
                result = session.sql(query).collect()
                for row in result:
                    row_dict = row.as_dict()
                    columns.append({
                        'name': row_dict.get('name', row_dict.get('NAME', '')),
                        'dtype': row_dict.get('type', row_dict.get('TYPE', '')),
                        'table': semantic_view
                    })
            except Exception as e:
                # Fallback - try to get from underlying tables
                pass
        elif tables:
            # Get columns from each table
            for table in tables:
                try:
                    query = f"DESCRIBE TABLE {database}.{schema}.{table}"
                    result = session.sql(query).collect()
                    for row in result:
                        row_dict = row.as_dict()
                        columns.append({
                            'name': row_dict.get('name', row_dict.get('NAME', '')),
                            'dtype': row_dict.get('type', row_dict.get('TYPE', '')),
                            'table': table
                        })
                except Exception as e:
                    continue
        
        return jsonify({'columns': columns})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/semantic-view-tables', methods=['POST'])
def get_semantic_view_tables():
    """Get tables referenced in a semantic view by parsing its DDL."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        semantic_view = data.get('semantic_view')
        debug = data.get('debug', False)
        
        if not all([database, schema, semantic_view]):
            return jsonify({'error': 'database, schema, and semantic_view are required'}), 400
        
        session = get_session()
        tables = []
        ddl_text = ""
        
        try:
            # Get the semantic view DDL
            query = f"SELECT GET_DDL('SEMANTIC VIEW', '{database}.{schema}.{semantic_view}') as ddl"
            result = session.sql(query).collect()
            
            if result:
                ddl_text = result[0]['DDL']
                import re
                
                # Semantic view syntax: TABLES ( [alias AS] table_name [...], ... )
                # Find the TABLES(...) section - need to handle nested parentheses
                # Find where TABLES starts
                tables_start = re.search(r'TABLES\s*\(', ddl_text, re.IGNORECASE)
                
                if tables_start:
                    # Find matching closing parenthesis by counting parens
                    start_pos = tables_start.end()
                    paren_count = 1
                    pos = start_pos
                    
                    while pos < len(ddl_text) and paren_count > 0:
                        if ddl_text[pos] == '(':
                            paren_count += 1
                        elif ddl_text[pos] == ')':
                            paren_count -= 1
                        pos += 1
                    
                    tables_content = ddl_text[start_pos:pos-1]
                    
                    # Now parse individual table definitions
                    # Split by table boundaries - look for patterns that start new table defs
                    # Each table def can have: [alias AS] qualified.table.name [PRIMARY KEY...] [UNIQUE...] [WITH SYNONYMS...] [COMMENT...]
                    
                    # Strategy: Find all "word AS qualified.name" or standalone qualified names
                    # Pattern 1: alias AS [db.][schema.]table
                    alias_pattern = r'(\w+)\s+AS\s+((?:[\w]+\.)*[\w]+)'
                    alias_matches = re.findall(alias_pattern, tables_content, re.IGNORECASE)
                    
                    seen_aliases = set()
                    for alias, full_table_name in alias_matches:
                        # Skip SQL keywords that might match
                        if alias.upper() in ['PRIMARY', 'UNIQUE', 'WITH', 'COMMENT', 'KEY', 'SYNONYMS']:
                            continue
                        # Extract just the table name from qualified name
                        table_name = full_table_name.split('.')[-1]
                        if alias not in seen_aliases:
                            tables.append({
                                'logical_name': alias,
                                'physical_name': table_name
                            })
                            seen_aliases.add(alias)
                    
                    # If no alias patterns found, look for standalone table names
                    if not tables:
                        # Look for table names at the start of definitions (after comma or start)
                        standalone_pattern = r'(?:^|,)\s*((?:[\w]+\.)*[\w]+)\s*(?:PRIMARY|UNIQUE|WITH|COMMENT|,|\)|$)'
                        standalone_matches = re.findall(standalone_pattern, tables_content, re.IGNORECASE)
                        for full_name in standalone_matches:
                            table_name = full_name.split('.')[-1]
                            if table_name.upper() not in ['PRIMARY', 'UNIQUE', 'WITH', 'COMMENT', 'KEY', 'SYNONYMS', 'AS']:
                                tables.append({
                                    'logical_name': table_name,
                                    'physical_name': table_name
                                })
                                
        except Exception as e:
            if debug:
                return jsonify({'error': str(e), 'ddl': ddl_text, 'tables': []})
            print(f"Error parsing semantic view DDL: {e}")
        
        # If we couldn't extract tables, return the semantic view itself
        if not tables:
            tables = [{'logical_name': semantic_view, 'physical_name': semantic_view}]
        
        response = {'tables': tables}
        if debug:
            response['ddl'] = ddl_text
        
        return jsonify(response)
    except Exception as e:
        return jsonify({'error': str(e), 'tables': []}), 200


@app.route('/api/table-columns', methods=['POST'])
def get_table_columns():
    """Get columns for a specific table or from semantic view dimensions/facts/metrics."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        table = data.get('table')
        is_semantic_view = data.get('is_semantic_view', False)
        semantic_view_name = data.get('semantic_view_name')
        logical_table_name = data.get('logical_table_name')
        
        if not all([database, schema, table]):
            return jsonify({'error': 'database, schema, and table are required'}), 400
        
        session = get_session()
        columns = []
        
        try:
            if is_semantic_view and semantic_view_name:
                # For semantic view, get dimensions, facts, and metrics for this logical table
                ddl_query = f"SELECT GET_DDL('SEMANTIC VIEW', '{database}.{schema}.{semantic_view_name}') as ddl"
                result = session.sql(ddl_query).collect()
                
                if result:
                    ddl = result[0]['DDL']
                    import re
                    
                    table_prefix = logical_table_name or table
                    
                    # Extract dimensions: table_alias.dimension_name AS ...
                    dim_pattern = rf'{re.escape(table_prefix)}\.(\w+)\s+AS\s+'
                    
                    # Find DIMENSIONS section
                    dims_match = re.search(r'DIMENSIONS\s*\((.*?)\)\s*(?:METRICS|COMMENT|$)', ddl, re.IGNORECASE | re.DOTALL)
                    if dims_match:
                        dims_content = dims_match.group(1)
                        dim_names = re.findall(rf'(?:PUBLIC\s+)?{re.escape(table_prefix)}\.(\w+)\s+AS', dims_content, re.IGNORECASE)
                        for name in dim_names:
                            columns.append({'name': name, 'dtype': 'DIMENSION'})
                    
                    # Find FACTS section
                    facts_match = re.search(r'FACTS\s*\((.*?)\)\s*(?:DIMENSIONS|METRICS|COMMENT|$)', ddl, re.IGNORECASE | re.DOTALL)
                    if facts_match:
                        facts_content = facts_match.group(1)
                        fact_names = re.findall(rf'(?:PUBLIC\s+|PRIVATE\s+)?{re.escape(table_prefix)}\.(\w+)\s+AS', facts_content, re.IGNORECASE)
                        for name in fact_names:
                            columns.append({'name': name, 'dtype': 'FACT'})
                    
                    # Find METRICS section
                    metrics_match = re.search(r'METRICS\s*\((.*?)\)\s*(?:COMMENT|$)', ddl, re.IGNORECASE | re.DOTALL)
                    if metrics_match:
                        metrics_content = metrics_match.group(1)
                        metric_names = re.findall(rf'(?:PUBLIC\s+|PRIVATE\s+)?{re.escape(table_prefix)}\.(\w+)\s+AS', metrics_content, re.IGNORECASE)
                        for name in metric_names:
                            columns.append({'name': name, 'dtype': 'METRIC'})
                
                # If no semantic columns found, fall back to physical table columns
                if not columns:
                    query = f"DESCRIBE TABLE {database}.{schema}.{table}"
                    result = session.sql(query).collect()
                    for row in result:
                        row_dict = row.as_dict()
                        columns.append({
                            'name': row_dict.get('name', row_dict.get('NAME', '')),
                            'dtype': row_dict.get('type', row_dict.get('TYPE', ''))
                        })
            else:
                # Regular table - get columns directly
                query = f"DESCRIBE TABLE {database}.{schema}.{table}"
                result = session.sql(query).collect()
                for row in result:
                    row_dict = row.as_dict()
                    columns.append({
                        'name': row_dict.get('name', row_dict.get('NAME', '')),
                        'dtype': row_dict.get('type', row_dict.get('TYPE', ''))
                    })
        except Exception as e:
            return jsonify({'error': str(e), 'columns': []})
        
        return jsonify({'columns': columns})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/llm-suggestions', methods=['POST'])
def get_llm_suggestions():
    """Get LLM-powered suggestions for feature engineering based on goal."""
    try:
        data = request.get_json()
        goal = data.get('goal', '')
        problem_type = data.get('problem_type', '')
        tables = data.get('tables', [])
        columns = data.get('columns', [])
        
        if not goal:
            return jsonify({'error': 'goal is required'}), 400
        
        session = get_session()
        
        # Build context about the data
        context_parts = []
        if tables:
            context_parts.append(f"Tables: {', '.join(tables)}")
        if columns:
            col_summary = ', '.join(columns[:20])  # Limit to first 20 columns
            if len(columns) > 20:
                col_summary += f"... and {len(columns) - 20} more"
            context_parts.append(f"Available columns: {col_summary}")
        if problem_type:
            context_parts.append(f"Problem type: {problem_type}")
        
        context = ". ".join(context_parts) if context_parts else "No additional context provided"
        
        prompt = f"""You are a machine learning expert helping with feature engineering.

User's Goal: {goal}
{context}

Provide practical, actionable suggestions for feature engineering. Include:
1. Recommended features to create or derive
2. Potential data transformations
3. Features that might be important for this goal
4. Any data quality considerations

Keep the response concise and focused (under 300 words). Use bullet points for clarity."""

        # Use Snowflake Cortex LLM
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'mistral-large2',
            '{prompt.replace("'", "''")}'
        ) as response
        """
        
        result = session.sql(query).collect()
        
        if result and len(result) > 0:
            response = result[0]['RESPONSE']
            return jsonify({
                'success': True,
                'suggestions': response
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No response from LLM'
            }), 500
            
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/profile', methods=['POST'])
def profile_table():
    """Profile a table and return column information."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        table = data.get('table')
        sample_size = data.get('sample_size', 10000)
        
        if not all([database, schema, table]):
            return jsonify({'error': 'database, schema, and table are required'}), 400
        
        profiler = get_profiler()
        profile = profiler.profile_table(database, schema, table, sample_size)
        
        return jsonify({
            'success': True,
            'profile': profile.to_dict()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/suggest-target', methods=['POST'])
def suggest_target():
    """Suggest target columns based on user's goal."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        table = data.get('table')
        goal = data.get('goal', '')
        
        if not all([database, schema, table]):
            return jsonify({'error': 'database, schema, and table are required'}), 400
        
        profiler = get_profiler()
        profile = profiler.profile_table(database, schema, table)
        suggested_targets, problem_type = profiler.suggest_target(profile, goal)
        
        return jsonify({
            'success': True,
            'suggested_targets': suggested_targets,
            'problem_type': problem_type
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/select-features', methods=['POST'])
def select_features():
    """Run feature selection on a table."""
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        table = data.get('table')
        target_column = data.get('target_column')
        goal = data.get('goal', '')
        top_k = data.get('top_k')
        methods = data.get('methods')
        sample_size = data.get('sample_size', 10000)
        
        if not all([database, schema, table, target_column]):
            return jsonify({
                'error': 'database, schema, table, and target_column are required'
            }), 400
        
        # Profile the table
        profiler = get_profiler()
        profile = profiler.profile_table(database, schema, table, sample_size)
        
        # Determine problem type
        _, problem_type = profiler.suggest_target(profile, goal)
        
        # Get feature columns
        feature_columns = profiler.get_feature_columns(profile, target_column)
        
        if len(feature_columns) == 0:
            return jsonify({
                'error': 'No valid feature columns found in the table'
            }), 400
        
        # Load data
        session = get_session()
        full_name = f"{database}.{schema}.{table}"
        
        # Select only needed columns
        columns = [target_column] + feature_columns
        
        row_count = profile.row_count
        if row_count > sample_size:
            df = session.table(full_name).select(columns).sample(n=sample_size).to_pandas()
        else:
            df = session.table(full_name).select(columns).to_pandas()
        
        # Run feature selection
        selector = FeatureSelector(problem_type=problem_type)
        result = selector.select_features(
            df=df,
            target_column=target_column,
            feature_columns=feature_columns,
            top_k=top_k,
            methods=methods
        )
        
        return jsonify({
            'success': True,
            'result': result.to_dict(),
            'table_info': {
                'database': database,
                'schema': schema,
                'table': table,
                'row_count': row_count,
                'sample_size': len(df)
            }
        })
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/preview-join', methods=['POST'])
def preview_join():
    """
    Preview the JOIN SQL that will be generated for a semantic view.
    Shows the SQL and all columns before running analysis.
    """
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        semantic_view = data.get('semantic_view')
        sample_size = data.get('sample_size', 10000)
        
        if not all([database, schema, semantic_view]):
            return jsonify({
                'error': 'database, schema, and semantic_view are required'
            }), 400
        
        session = get_session()
        
        # Get semantic view DDL
        query = f"SELECT GET_DDL('SEMANTIC VIEW', '{database}.{schema}.{semantic_view}') as ddl"
        result = session.sql(query).collect()
        
        if not result:
            return jsonify({
                'error': 'Could not retrieve semantic view DDL'
            }), 404
        
        ddl_text = result[0]['DDL']
        
        # Parse the DDL
        parsed_info = _parse_semantic_view_ddl(ddl_text, database, schema)
        tables = parsed_info['tables']
        table_aliases = parsed_info['aliases']
        relationships = parsed_info['relationships']
        all_columns_info = parsed_info['columns']
        
        # Build JOIN SQL
        join_sql = None
        if len(tables) > 1 and relationships:
            join_sql = _build_join_sql(database, schema, tables, table_aliases, relationships, all_columns_info, sample_size)
        elif len(tables) == 1:
            join_sql = f"SELECT * FROM {database}.{schema}.{tables[0]} LIMIT {sample_size}"
        else:
            join_sql = _build_join_sql_by_column_names(database, schema, tables, table_aliases, all_columns_info, sample_size)
        
        # Get actual columns that will be in the result
        preview_df = session.sql(join_sql.replace(f"LIMIT {sample_size}", "LIMIT 1")).to_pandas()
        actual_columns = list(preview_df.columns)
        
        return jsonify({
            'success': True,
            'join_sql': join_sql,
            'tables': tables,
            'table_aliases': table_aliases,
            'all_columns': all_columns_info,
            'actual_columns': actual_columns,
            'n_tables': len(tables),
            'n_columns': len(actual_columns),
            'relationships': relationships
        })
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/analyze', methods=['POST'])
def analyze_full():
    """
    Full analysis endpoint: profile table, suggest target, and run feature selection.
    This is the main endpoint for the automated feature selection workflow.
    
    Supports:
    - Single or multiple tables
    - Semantic view as data source (auto-joins ALL tables)
    - Explicit problem type selection
    - Automatic JOIN generation from semantic view relationships
    """
    try:
        data = request.get_json()
        database = data.get('database')
        schema = data.get('schema')
        table = data.get('table')  # Primary table (for non-semantic views)
        tables = data.get('tables', [table] if table else [])  # All tables
        semantic_view = data.get('semantic_view')  # Semantic view as alternative source
        goal = data.get('goal', 'Feature selection analysis')  # Optional with default
        problem_type = data.get('problem_type')  # User-specified problem type
        target_column = data.get('target_column')  # Required
        target_table = data.get('target_table')  # Required for semantic views
        top_k = data.get('top_k', 10)
        sample_size = data.get('sample_size', 10000)
        
        print(f"DEBUG /api/analyze: database={database}, schema={schema}, tables={tables}, semantic_view={semantic_view}")
        
        # Validate: need database, schema, and either tables or semantic_view
        if not all([database, schema]):
            return jsonify({
                'error': 'database and schema are required'
            }), 400
        
        # If semantic_view is provided, parse it to get tables and relationships
        join_sql = None
        all_columns_info = []
        table_aliases = {}
        
        if semantic_view:
            # Parse semantic view to extract tables, relationships, and build auto-join
            try:
                import re
                session = get_session()
                query = f"SELECT GET_DDL('SEMANTIC VIEW', '{database}.{schema}.{semantic_view}') as ddl"
                print(f"DEBUG: Running query: {query}")
                result = session.sql(query).collect()
                
                if result:
                    ddl_text = result[0]['DDL']
                    print(f"DEBUG: Got DDL of length {len(ddl_text)}")
                    
                    # Parse the semantic view DDL to extract tables and relationships
                    parsed_info = _parse_semantic_view_ddl(ddl_text, database, schema)
                    tables = parsed_info['tables']
                    table_aliases = parsed_info['aliases']
                    relationships = parsed_info['relationships']
                    all_columns_info = parsed_info['columns']
                    
                    print(f"DEBUG: Parsed {len(tables)} tables, {len(relationships)} relationships, {len(all_columns_info)} columns")
                    
                    # Build automatic JOIN SQL from relationships
                    if len(tables) > 1 and relationships:
                        join_sql = _build_join_sql(database, schema, tables, table_aliases, relationships, all_columns_info, sample_size)
                        print(f"DEBUG: Generated JOIN SQL: {join_sql[:200]}...")
                    elif len(tables) == 1:
                        # Single table - no join needed
                        join_sql = f"SELECT * FROM {database}.{schema}.{tables[0]} LIMIT {sample_size}"
                    else:
                        # Multiple tables but no relationships found - try common column names
                        join_sql = _build_join_sql_by_column_names(database, schema, tables, table_aliases, all_columns_info, sample_size)
                        print(f"DEBUG: Generated JOIN SQL (by column names): {join_sql[:200]}...")
            except Exception as e:
                print(f"Warning: Could not parse semantic view: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    'error': f'Failed to parse semantic view: {str(e)}'
                }), 500
        
        print(f"DEBUG: Final tables list: {tables}")
        
        if len(tables) == 0:
            return jsonify({
                'error': 'At least one table is required. Provide tables directly or via semantic_view.',
                'debug': {
                    'semantic_view': semantic_view,
                    'received_tables': data.get('tables'),
                    'received_table': data.get('table')
                }
            }), 400
        
        if not problem_type:
            return jsonify({
                'error': 'problem_type is required (classification, regression, timeseries, or clustering)'
            }), 400
        
        # Target column is optional for clustering (unsupervised learning)
        if not target_column and problem_type != 'clustering':
            return jsonify({
                'error': 'target_column is required for supervised learning (classification, regression, timeseries)'
            }), 400
        
        session = get_session()
        
        # Step 1: Load data
        if join_sql:
            # Use the auto-generated JOIN SQL
            print(f"DEBUG: Executing JOIN SQL:\n{join_sql}")
            try:
                df = session.sql(join_sql).to_pandas()
                print(f"DEBUG: Loaded {len(df)} rows, {len(df.columns)} columns")
                print(f"DEBUG: Column names: {list(df.columns)}")
                print(f"DEBUG: Column dtypes: {df.dtypes.to_dict()}")
            except Exception as e:
                print(f"ERROR converting to pandas: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    'error': f'Failed to fetch a pandas DataFrame. The error is: {str(e)}',
                    'sql': join_sql,
                    'traceback': traceback.format_exc()
                }), 500
        elif len(tables) == 1:
            # Single table - no join needed
            full_name = f"{database}.{schema}.{tables[0]}"
            df = session.table(full_name).limit(sample_size).to_pandas()
        else:
            return jsonify({
                'error': 'Multiple tables provided but could not generate JOIN SQL'
            }), 400
        
        # Ensure target column exists (if provided)
        # For semantic views with JOINs, columns are prefixed with table name
        actual_target_column = None
        
        if target_column:  # Only validate if target column is provided
            actual_target_column = target_column
            if join_sql and target_table:
                # Look for TABLE_COLUMN format
                prefixed_target = f"{target_table}_{target_column}"
                if prefixed_target in df.columns:
                    actual_target_column = prefixed_target
                elif target_column not in df.columns:
                    # Try to find it with any table prefix
                    matching_cols = [c for c in df.columns if c.endswith(f"_{target_column}")]
                    if matching_cols:
                        actual_target_column = matching_cols[0]
                    else:
                        return jsonify({
                            'error': f'Target column "{target_column}" not found in the data. Available columns: {list(df.columns)}'
                        }), 400
            elif target_column not in df.columns:
                return jsonify({
                    'error': f'Target column "{target_column}" not found in the data. Available columns: {list(df.columns)}'
                }), 400
        
        # Step 2: Determine feature columns (all columns except target)
        if actual_target_column:
            feature_columns = [c for c in df.columns if c != actual_target_column]
        else:
            # For clustering, use all columns
            feature_columns = list(df.columns)
        
        if len(feature_columns) == 0:
            return jsonify({
                'error': 'No feature columns available after removing target column'
            }), 400
        
        # Step 3: Run feature selection
        selector = FeatureSelector(problem_type=problem_type)
        result = selector.select_features(
            df=df,
            target_column=actual_target_column,
            feature_columns=feature_columns,
            top_k=top_k
        )
        
        # Step 4: Prepare response with JOIN information
        response = {
            'success': True,
            'goal': goal,
            'problem_type': problem_type,
            'target_column': target_column,
            'target_table': target_table or tables[0] if tables else None,
            'feature_selection': result.to_dict(),
            'table_info': {
                'database': database,
                'schema': schema,
                'tables': tables,
                'n_tables': len(tables),
                'row_count': len(df),
                'sample_size': len(df),
                'n_features_analyzed': len(feature_columns)
            }
        }
        
        # Add JOIN SQL and column information if semantic view was used
        if join_sql:
            response['join_info'] = {
                'join_sql': join_sql,
                'all_columns': all_columns_info,
                'table_aliases': table_aliases
            }
        
        return jsonify(response)
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


def _parse_semantic_view_ddl(ddl_text, database, schema):
    """
    Parse semantic view DDL to extract tables, relationships, and columns.
    
    Returns:
        dict with keys: tables, aliases, relationships, columns
    """
    import re
    
    tables = []
    aliases = {}  # alias -> physical_table_name
    relationships = []  # list of (left_table, left_col, right_table, right_col)
    columns = []  # list of {table, column, type}
    
    # Extract TABLES section
    tables_match = re.search(r'TABLES\s*\((.*?)\)\s*(?:RELATIONSHIPS|DIMENSIONS|FACTS|METRICS|$)', ddl_text, re.IGNORECASE | re.DOTALL)
    
    if tables_match:
        tables_content = tables_match.group(1)
        
        # Parse table definitions - format: fully.qualified.name primary key (COLUMN_ID)
        # Split by comma, but be careful with nested parentheses
        table_lines = re.split(r',\s*(?=[A-Z_]+\.[A-Z_]+\.)', tables_content)
        
        for line in table_lines:
            # Extract: SCHEMA.TABLE primary key (COLUMN)
            table_match = re.search(r'([\w]+)\.([\w]+)\.([\w]+)\s+primary\s+key', line, re.IGNORECASE)
            if table_match:
                db_name = table_match.group(1)
                schema_name = table_match.group(2)
                table_name = table_match.group(3)
                
                tables.append(table_name)
                # Use table name as alias by default
                aliases[table_name] = table_name
                
                # Extract PRIMARY KEY column
                pk_match = re.search(r'primary\s+key\s*\(\s*([\w]+)\s*\)', line, re.IGNORECASE)
                if pk_match:
                    pk_col = pk_match.group(1)
                    columns.append({'table': table_name, 'column': pk_col, 'type': 'PRIMARY_KEY', 'alias': table_name})
    
    # Extract RELATIONSHIPS section (separate from TABLES)
    # Format: REL1 as TABLE1(COL1) references TABLE2(COL2)
    rel_match = re.search(r'RELATIONSHIPS\s*\((.*?)\)\s*(?:FACTS|DIMENSIONS|METRICS|WITH|$)', ddl_text, re.IGNORECASE | re.DOTALL)
    
    if rel_match:
        rel_content = rel_match.group(1)
        # Pattern: REL_NAME as LEFT_TABLE(LEFT_COL) references RIGHT_TABLE(RIGHT_COL)
        rel_pattern = r'(\w+)\s+as\s+(\w+)\s*\(\s*(\w+)\s*\)\s+references\s+(\w+)\s*\(\s*(\w+)\s*\)'
        
        for match in re.finditer(rel_pattern, rel_content, re.IGNORECASE):
            rel_name = match.group(1)
            left_table = match.group(2)
            left_col = match.group(3)
            right_table = match.group(4)
            right_col = match.group(5)
            
            relationships.append({
                'name': rel_name,
                'left_table': left_table,
                'left_column': left_col,
                'right_table': right_table,
                'right_column': right_col
            })
    
    # Extract DIMENSIONS
    dims_match = re.search(r'DIMENSIONS\s*\((.*?)\)\s*(?:FACTS|METRICS|WITH|$)', ddl_text, re.IGNORECASE | re.DOTALL)
    if dims_match:
        dims_content = dims_match.group(1)
        # Parse: TABLE.COLUMN AS NAME
        dim_pattern = r'(\w+)\.(\w+)\s+as\s+(\w+)'
        for match in re.finditer(dim_pattern, dims_content, re.IGNORECASE):
            table_ref = match.group(1)
            col_name = match.group(2)
            logical_name = match.group(3)
            table_name = aliases.get(table_ref, table_ref)
            columns.append({'table': table_name, 'column': col_name, 'type': 'DIMENSION', 'logical_name': logical_name})
    
    # Extract FACTS
    facts_match = re.search(r'FACTS\s*\((.*?)\)\s*(?:DIMENSIONS|METRICS|WITH|$)', ddl_text, re.IGNORECASE | re.DOTALL)
    if facts_match:
        facts_content = facts_match.group(1)
        fact_pattern = r'(\w+)\.(\w+)\s+as\s+(\w+)'
        for match in re.finditer(fact_pattern, facts_content, re.IGNORECASE):
            table_ref = match.group(1)
            col_name = match.group(2)
            logical_name = match.group(3)
            table_name = aliases.get(table_ref, table_ref)
            columns.append({'table': table_name, 'column': col_name, 'type': 'FACT', 'logical_name': logical_name})
    
    # Extract METRICS
    metrics_match = re.search(r'METRICS\s*\((.*?)\)\s*(?:WITH|$)', ddl_text, re.IGNORECASE | re.DOTALL)
    if metrics_match:
        metrics_content = metrics_match.group(1)
        # Metrics can be computed, so we look for simple column references
        metric_pattern = r'(\w+)\.(\w+)\s+as\s+(\w+)'
        for match in re.finditer(metric_pattern, metrics_content, re.IGNORECASE):
            table_ref = match.group(1)
            col_name = match.group(2)
            logical_name = match.group(3)
            table_name = aliases.get(table_ref, table_ref)
            columns.append({'table': table_name, 'column': col_name, 'type': 'METRIC', 'logical_name': logical_name})
    
    return {
        'tables': tables,
        'aliases': aliases,
        'relationships': relationships,
        'columns': columns
    }


def _build_join_sql(database, schema, tables, aliases, relationships, all_columns, sample_size):
    """
    Build JOIN SQL from parsed relationships.
    Explicitly selects columns to avoid duplicate column names.
    Casts TIMESTAMP/DATE types to VARCHAR to avoid pandas conversion issues.
    """
    if len(tables) == 0:
        return None
    
    # Build FROM clause with JOINs
    base_table = tables[0]
    base_alias = _get_alias_for_table(base_table, aliases)
    
    from_clause = f"FROM {database}.{schema}.{base_table} {base_alias}"
    joined_tables = {base_table}
    
    # Add JOINs based on relationships
    for rel in relationships:
        left_table = rel['left_table']
        right_table = rel['right_table']
        left_col = rel['left_column']
        right_col = rel['right_column']
        
        left_alias = _get_alias_for_table(left_table, aliases)
        right_alias = _get_alias_for_table(right_table, aliases)
        
        # Only join if at least one table is already in the query
        if left_table in joined_tables and right_table not in joined_tables:
            from_clause += f"\nLEFT JOIN {database}.{schema}.{right_table} {right_alias} ON {left_alias}.{left_col} = {right_alias}.{right_col}"
            joined_tables.add(right_table)
        elif right_table in joined_tables and left_table not in joined_tables:
            from_clause += f"\nLEFT JOIN {database}.{schema}.{left_table} {left_alias} ON {right_alias}.{right_col} = {left_alias}.{left_col}"
            joined_tables.add(left_table)
    
    # Add any remaining tables with CROSS JOIN (if no relationship found)
    for table in tables:
        if table not in joined_tables:
            alias = _get_alias_for_table(table, aliases)
            from_clause += f"\nCROSS JOIN {database}.{schema}.{table} {alias}"
            joined_tables.add(table)
    
    # Build SELECT clause with explicit column names to avoid duplicates
    # Group columns by table and deduplicate
    columns_by_table = {}
    for col_info in all_columns:
        table = col_info['table']
        column = col_info['column']
        col_type = col_info.get('type', 'UNKNOWN')
        if table not in columns_by_table:
            columns_by_table[table] = {}
        # Use column name as key to avoid duplicates
        if column not in columns_by_table[table]:
            columns_by_table[table][column] = col_type
    
    # Build SELECT list with table prefix to make unique
    # Cast DATE/TIMESTAMP columns to VARCHAR to avoid pandas issues
    select_items = []
    timestamp_columns = ['CREATED_AT', 'TRANSACTION_TS', 'HIRE_DATE', 'SIGNUP_DATE', 
                        'LAST_RESTOCKED', 'START_DATE', 'END_DATE', 'OPEN_DATE']
    
    for table in joined_tables:
        table_alias = _get_alias_for_table(table, aliases)
        if table in columns_by_table:
            for col_name, col_type in columns_by_table[table].items():
                # Cast timestamp/date columns to VARCHAR
                if col_name in timestamp_columns or 'DATE' in col_name or 'TIMESTAMP' in col_name or '_TS' in col_name:
                    select_items.append(f"TO_VARCHAR({table_alias}.{col_name}) AS {table}_{col_name}")
                else:
                    select_items.append(f"{table_alias}.{col_name} AS {table}_{col_name}")
        else:
            # If no column info, select all from this table
            select_items.append(f"{table_alias}.*")
    
    select_clause = "SELECT " + ",\n       ".join(select_items)
    
    query = f"{select_clause}\n{from_clause}\nLIMIT {sample_size}"
    
    return query


def _get_alias_for_table(table_name, aliases):
    """Get the alias for a table from the aliases dict, or use the table name."""
    for alias, tbl in aliases.items():
        if tbl == table_name:
            return alias
    return table_name[:3].lower()  # Default: first 3 chars


def _build_join_sql_by_column_names(database, schema, tables, aliases, all_columns, sample_size):
    """
    Build JOIN SQL by matching common column names across tables.
    Fallback when no explicit relationships are defined.
    """
    if len(tables) == 0:
        return None
    
    if len(tables) == 1:
        return f"SELECT * FROM {database}.{schema}.{tables[0]} LIMIT {sample_size}"
    
    # Build column index by table
    table_columns = {}
    for col_info in all_columns:
        table = col_info['table']
        column = col_info['column']
        if table not in table_columns:
            table_columns[table] = []
        table_columns[table].append(column)
    
    # Start with first table
    base_table = tables[0]
    base_alias = _get_alias_for_table(base_table, aliases) 
    
    query = f"SELECT * FROM {database}.{schema}.{base_table} {base_alias}"
    joined_tables = {base_table}
    
    # Try to join each remaining table by finding common columns
    for table in tables[1:]:
        table_alias = _get_alias_for_table(table, aliases)
        base_cols = set(table_columns.get(base_table, []))
        table_cols = set(table_columns.get(table, []))
        
        # Find common columns (potential join keys)
        common_cols = base_cols & table_cols
        
        if common_cols:
            # Use the first common column as join key
            join_col = list(common_cols)[0]
            query += f"\nLEFT JOIN {database}.{schema}.{table} {table_alias} ON {base_alias}.{join_col} = {table_alias}.{join_col}"
        else:
            # No common columns - use CROSS JOIN
            query += f"\nCROSS JOIN {database}.{schema}.{table} {table_alias}"
        
        joined_tables.add(table)
    
    query += f"\nLIMIT {sample_size}"
    
    return query


def _load_multi_table_data(session, database, schema, tables, join_config, target_column, feature_columns, sample_size):
    """
    Load data from multiple tables, optionally with joins.
    
    If no join config provided, loads from first table only.
    """
    if not join_config or not join_config.get('joins'):
        # No joins defined - just use first table
        full_name = f"{database}.{schema}.{tables[0]}"
        columns = [target_column] + feature_columns if target_column else feature_columns
        return session.table(full_name).select(columns).limit(sample_size).to_pandas()
    
    # Build JOIN query from config
    joins = join_config.get('joins', [])
    
    # Start with first table
    base_table = f"{database}.{schema}.{tables[0]}"
    query_parts = [f"SELECT * FROM {base_table} t0"]
    
    joined_tables = {tables[0]: 't0'}
    alias_counter = 1
    
    for join in joins:
        left_table = join.get('leftTable')
        right_table = join.get('rightTable')
        left_col = join.get('leftColumn')
        right_col = join.get('rightColumn')
        join_type = join.get('joinType', 'LEFT')
        
        if right_table not in joined_tables:
            right_alias = f"t{alias_counter}"
            joined_tables[right_table] = right_alias
            alias_counter += 1
            
            left_alias = joined_tables.get(left_table, 't0')
            full_right = f"{database}.{schema}.{right_table}"
            
            query_parts.append(
                f"{join_type} JOIN {full_right} {right_alias} "
                f"ON {left_alias}.{left_col} = {right_alias}.{right_col}"
            )
    
    # Add LIMIT
    query = " ".join(query_parts) + f" LIMIT {sample_size}"
    
    return session.sql(query).to_pandas()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)


# Serve frontend for SPCS deployment
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    """Serve React frontend static files."""
    if path and os.path.exists(os.path.join(STATIC_FOLDER, path)):
        return send_from_directory(STATIC_FOLDER, path)
    # For SPA routing, serve index.html for all non-API routes
    if os.path.exists(os.path.join(STATIC_FOLDER, 'index.html')):
        return send_from_directory(STATIC_FOLDER, 'index.html')
    return jsonify({'error': 'Frontend not found', 'hint': 'Build frontend first'}), 404
