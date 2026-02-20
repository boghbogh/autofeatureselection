"""
Feature Selection Engine
Implements multiple feature selection methods and ensemble ranking.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict, field
from datetime import datetime
import time
from sklearn.feature_selection import (
    VarianceThreshold,
    SelectKBest,
    mutual_info_classif,
    mutual_info_regression,
    chi2,
    f_classif,
    f_regression,
    RFE
)
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')


@dataclass
class FeatureScore:
    """Score for a single feature from one method."""
    feature: str
    score: float
    rank: int
    method: str


@dataclass
class AnalysisStep:
    """Detailed log of a single analysis step."""
    step_number: int
    step_name: str
    method: str
    description: str
    model_info: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    findings: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    timestamp: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass 
class FeatureRanking:
    """Combined ranking for a feature across all methods."""
    feature: str
    combined_score: float
    rank: int
    method_scores: Dict[str, float]
    method_ranks: Dict[str, int]
    reasons: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SelectionResult:
    """Complete result from feature selection."""
    rankings: List[FeatureRanking]
    method_results: Dict[str, List[FeatureScore]]
    problem_type: str
    target_column: str
    n_features_analyzed: int
    n_samples_used: int
    correlation_matrix: Optional[Dict[str, Dict[str, float]]] = None
    analysis_log: List[AnalysisStep] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'rankings': [r.to_dict() for r in self.rankings],
            'method_results': {
                method: [asdict(s) for s in scores]
                for method, scores in self.method_results.items()
            },
            'problem_type': self.problem_type,
            'target_column': self.target_column,
            'n_features_analyzed': self.n_features_analyzed,
            'n_samples_used': self.n_samples_used,
            'correlation_matrix': self.correlation_matrix,
            'analysis_log': [step.to_dict() for step in self.analysis_log]
        }


class FeatureSelector:
    """Automated feature selection using multiple methods."""
    
    METHODS = [
        'variance',
        'correlation',
        'mutual_information',
        'statistical_test',
        'tree_importance',
        'permutation_importance',
        'rfe'
    ]
    
    def __init__(self, problem_type: str = 'classification'):
        """
        Initialize the feature selector.
        
        Args:
            problem_type: 'classification', 'regression', 'timeseries', or 'clustering'
        """
        self.problem_type = problem_type
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.analysis_log: List[AnalysisStep] = []
        self._step_counter = 0
    
    def _log_step(
        self,
        step_name: str,
        method: str,
        description: str,
        model_info: Dict[str, Any] = None,
        metrics: Dict[str, Any] = None,
        findings: List[str] = None,
        duration: float = 0.0
    ) -> None:
        """Add a step to the analysis log."""
        self._step_counter += 1
        step = AnalysisStep(
            step_number=self._step_counter,
            step_name=step_name,
            method=method,
            description=description,
            model_info=model_info or {},
            metrics=metrics or {},
            findings=findings or [],
            duration_seconds=round(duration, 3),
            timestamp=datetime.now().isoformat()
        )
        self.analysis_log.append(step)
    
    def select_features(
        self,
        df: pd.DataFrame,
        target_column: str,
        feature_columns: List[str],
        top_k: Optional[int] = None,
        methods: Optional[List[str]] = None
    ) -> SelectionResult:
        """
        Run feature selection using multiple methods.
        
        Args:
            df: DataFrame with features and target
            target_column: Name of target column
            feature_columns: List of feature column names
            top_k: Number of top features to return (default: all)
            methods: List of methods to use (default: all)
            
        Returns:
            SelectionResult with rankings and method-specific results
        """
        methods = methods or self.METHODS
        self.analysis_log = []  # Reset log
        self._step_counter = 0
        
        # Log initialization
        self._log_step(
            step_name="Initialization",
            method="setup",
            description=f"Starting feature selection for {self.problem_type} problem",
            model_info={"problem_type": self.problem_type, "methods_to_run": methods},
            metrics={"input_features": len(feature_columns), "input_rows": len(df)},
            findings=[f"Target column: {target_column}", f"Will run {len(methods)} selection methods"]
        )
        
        # Prepare data
        start_time = time.time()
        X, y, valid_features = self._prepare_data(df, target_column, feature_columns)
        prep_duration = time.time() - start_time
        
        if len(valid_features) == 0:
            raise ValueError("No valid features found after preprocessing")
        
        # Log data preparation
        removed_features = set(feature_columns) - set(valid_features)
        self._log_step(
            step_name="Data Preparation",
            method="preprocessing",
            description=f"Prepared {len(valid_features)} features and {len(X)} samples for analysis",
            model_info={
                "encoding": "LabelEncoder for categorical features",
                "null_handling": "Median imputation for numeric, '__NULL__' category for categorical"
            },
            metrics={
                "valid_features": len(valid_features),
                "removed_features": len(removed_features),
                "samples_after_cleaning": len(X),
                "categorical_encoded": len(self.label_encoders)
            },
            findings=[
                f"Encoded {len(self.label_encoders)} categorical features",
                f"Removed {len(removed_features)} invalid features" if removed_features else "All features valid"
            ],
            duration=prep_duration
        )
        
        # Run each method with logging
        method_results = {}
        
        if 'variance' in methods:
            start = time.time()
            method_results['variance'] = self._variance_selection(X, valid_features)
            self._log_variance_step(method_results['variance'], X, time.time() - start)
        
        if 'correlation' in methods:
            start = time.time()
            method_results['correlation'] = self._correlation_selection(X, y, valid_features)
            self._log_correlation_step(method_results['correlation'], time.time() - start)
        
        if 'mutual_information' in methods:
            start = time.time()
            method_results['mutual_information'] = self._mutual_info_selection(X, y, valid_features)
            self._log_mutual_info_step(method_results['mutual_information'], time.time() - start)
        
        if 'statistical_test' in methods:
            start = time.time()
            method_results['statistical_test'] = self._statistical_test_selection(X, y, valid_features)
            self._log_statistical_step(method_results['statistical_test'], time.time() - start)
        
        if 'tree_importance' in methods:
            start = time.time()
            method_results['tree_importance'] = self._tree_importance_selection(X, y, valid_features)
            self._log_tree_step(method_results['tree_importance'], X, y, time.time() - start)
        
        if 'permutation_importance' in methods:
            start = time.time()
            method_results['permutation_importance'] = self._permutation_importance_selection(X, y, valid_features)
            self._log_permutation_step(method_results['permutation_importance'], X, time.time() - start)
        
        if 'rfe' in methods:
            start = time.time()
            method_results['rfe'] = self._rfe_selection(X, y, valid_features)
            self._log_rfe_step(method_results['rfe'], X, time.time() - start)
        
        # Compute correlation matrix
        start = time.time()
        corr_matrix = self._compute_correlation_matrix(X, valid_features)
        
        # Combine rankings
        rankings = self._combine_rankings(method_results, valid_features)
        
        # Log final ranking
        self._log_step(
            step_name="Ensemble Ranking",
            method="rank_aggregation",
            description="Combined rankings from all methods using weighted rank aggregation",
            model_info={
                "weights": {
                    "variance": 0.5, "correlation": 1.0, "mutual_information": 1.5,
                    "statistical_test": 1.0, "tree_importance": 2.0,
                    "permutation_importance": 2.0, "rfe": 1.5
                },
                "aggregation": "Weighted average rank, inverted to score"
            },
            metrics={"methods_combined": len(method_results)},
            findings=[
                f"Top feature: {rankings[0].feature} (score: {rankings[0].combined_score:.4f})" if rankings else "No features ranked",
                f"Top 3 features: {', '.join([r.feature for r in rankings[:3]])}" if len(rankings) >= 3 else ""
            ],
            duration=time.time() - start
        )
        
        # Limit to top_k if specified
        if top_k is not None:
            rankings = rankings[:top_k]
        
        return SelectionResult(
            rankings=rankings,
            method_results=method_results,
            problem_type=self.problem_type,
            target_column=target_column,
            n_features_analyzed=len(valid_features),
            n_samples_used=len(X),
            correlation_matrix=corr_matrix,
            analysis_log=self.analysis_log
        )
    
    def _prepare_data(
        self,
        df: pd.DataFrame,
        target_column: str,
        feature_columns: List[str]
    ) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """Prepare data for feature selection."""
        # Make a copy to avoid modifying original
        df = df.copy()
        
        # Handle target column
        y = df[target_column].values
        if self.problem_type == 'classification':
            if y.dtype == object or str(y.dtype) == 'category':
                le = LabelEncoder()
                y = le.fit_transform(y.astype(str))
        
        # Handle features
        valid_features = []
        X_list = []
        
        for col in feature_columns:
            if col not in df.columns:
                continue
                
            col_data = df[col]
            
            # Skip columns with all nulls
            if col_data.isna().all():
                continue
            
            # Handle different types
            if col_data.dtype == object or str(col_data.dtype) == 'category':
                # Encode categorical
                le = LabelEncoder()
                # Handle nulls
                col_data = col_data.fillna('__NULL__')
                encoded = le.fit_transform(col_data.astype(str))
                X_list.append(encoded)
                self.label_encoders[col] = le
            elif np.issubdtype(col_data.dtype, np.number):
                # Fill numeric nulls with median
                col_data = col_data.fillna(col_data.median())
                X_list.append(col_data.values)
            else:
                # Skip other types
                continue
            
            valid_features.append(col)
        
        if len(X_list) == 0:
            return np.array([]), y, []
        
        X = np.column_stack(X_list)
        
        # Remove rows with NaN in target
        mask = ~pd.isna(y)
        X = X[mask]
        y = y[mask]
        
        return X, y, valid_features
    
    def _variance_selection(
        self,
        X: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on variance."""
        # Calculate variance for each feature
        variances = np.var(X, axis=0)
        
        # Create scores (higher variance = higher score)
        scores = []
        for i, (feat, var) in enumerate(zip(features, variances)):
            scores.append(FeatureScore(
                feature=feat,
                score=float(var),
                rank=0,  # Will be set later
                method='variance'
            ))
        
        # Sort by score descending and assign ranks
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _correlation_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on correlation with target."""
        scores = []
        
        for i, feat in enumerate(features):
            # Calculate correlation with target
            try:
                corr = np.abs(np.corrcoef(X[:, i], y)[0, 1])
                if np.isnan(corr):
                    corr = 0.0
            except:
                corr = 0.0
            
            scores.append(FeatureScore(
                feature=feat,
                score=float(corr),
                rank=0,
                method='correlation'
            ))
        
        # Sort and rank
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _mutual_info_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on mutual information."""
        if self.problem_type == 'classification':
            mi_scores = mutual_info_classif(X, y, random_state=42)
        else:
            mi_scores = mutual_info_regression(X, y, random_state=42)
        
        scores = []
        for feat, mi in zip(features, mi_scores):
            scores.append(FeatureScore(
                feature=feat,
                score=float(mi),
                rank=0,
                method='mutual_information'
            ))
        
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _statistical_test_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on statistical tests (chi2/ANOVA)."""
        # Ensure non-negative values for chi2
        X_scaled = X - X.min(axis=0)
        
        if self.problem_type == 'classification':
            try:
                test_scores, _ = chi2(X_scaled, y)
            except:
                test_scores, _ = f_classif(X, y)
        else:
            test_scores, _ = f_regression(X, y)
        
        # Handle NaN/inf values
        test_scores = np.nan_to_num(test_scores, nan=0.0, posinf=0.0, neginf=0.0)
        
        scores = []
        for feat, ts in zip(features, test_scores):
            scores.append(FeatureScore(
                feature=feat,
                score=float(ts),
                rank=0,
                method='statistical_test'
            ))
        
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _tree_importance_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on Random Forest feature importance."""
        if self.problem_type == 'classification':
            model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
        else:
            model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        
        model.fit(X, y)
        importances = model.feature_importances_
        
        scores = []
        for feat, imp in zip(features, importances):
            scores.append(FeatureScore(
                feature=feat,
                score=float(imp),
                rank=0,
                method='tree_importance'
            ))
        
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _permutation_importance_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features based on permutation importance."""
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        if self.problem_type == 'classification':
            model = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1)
        else:
            model = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1)
        
        model.fit(X_train, y_train)
        
        # Calculate permutation importance
        perm_importance = permutation_importance(
            model, X_test, y_test, n_repeats=10, random_state=42, n_jobs=-1
        )
        
        scores = []
        for feat, imp in zip(features, perm_importance.importances_mean):
            scores.append(FeatureScore(
                feature=feat,
                score=float(max(0, imp)),  # Clip negative values
                rank=0,
                method='permutation_importance'
            ))
        
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _rfe_selection(
        self,
        X: np.ndarray,
        y: np.ndarray,
        features: List[str]
    ) -> List[FeatureScore]:
        """Select features using Recursive Feature Elimination."""
        n_features = X.shape[1]
        n_select = max(1, n_features // 2)  # Select top half
        
        if self.problem_type == 'classification':
            estimator = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1)
        else:
            estimator = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1)
        
        rfe = RFE(estimator, n_features_to_select=n_select, step=1)
        rfe.fit(X, y)
        
        # RFE ranking (1 = selected, higher = eliminated earlier)
        # Convert to scores (lower rank = higher score)
        max_rank = rfe.ranking_.max()
        scores = []
        for feat, rank in zip(features, rfe.ranking_):
            # Invert ranking so selected features have higher scores
            score = (max_rank - rank + 1) / max_rank
            scores.append(FeatureScore(
                feature=feat,
                score=float(score),
                rank=0,
                method='rfe'
            ))
        
        scores.sort(key=lambda x: x.score, reverse=True)
        for i, s in enumerate(scores):
            s.rank = i + 1
        
        return scores
    
    def _compute_correlation_matrix(
        self,
        X: np.ndarray,
        features: List[str]
    ) -> Dict[str, Dict[str, float]]:
        """Compute correlation matrix between features."""
        corr_matrix = np.corrcoef(X, rowvar=False)
        
        result = {}
        for i, feat_i in enumerate(features):
            result[feat_i] = {}
            for j, feat_j in enumerate(features):
                corr = corr_matrix[i, j]
                if np.isnan(corr):
                    corr = 0.0
                result[feat_i][feat_j] = round(float(corr), 4)
        
        return result
    
    def _combine_rankings(
        self,
        method_results: Dict[str, List[FeatureScore]],
        features: List[str]
    ) -> List[FeatureRanking]:
        """Combine rankings from all methods into a final ranking."""
        # Weights for different methods (can be tuned)
        method_weights = {
            'variance': 0.5,
            'correlation': 1.0,
            'mutual_information': 1.5,
            'statistical_test': 1.0,
            'tree_importance': 2.0,
            'permutation_importance': 2.0,
            'rfe': 1.5
        }
        
        feature_data = {feat: {
            'scores': {},
            'ranks': {},
            'weighted_rank_sum': 0,
            'total_weight': 0
        } for feat in features}
        
        # Collect scores and ranks for each feature
        for method, scores in method_results.items():
            weight = method_weights.get(method, 1.0)
            for score in scores:
                feat = score.feature
                if feat in feature_data:
                    feature_data[feat]['scores'][method] = score.score
                    feature_data[feat]['ranks'][method] = score.rank
                    feature_data[feat]['weighted_rank_sum'] += score.rank * weight
                    feature_data[feat]['total_weight'] += weight
        
        # Calculate combined score (lower is better for rank-based)
        rankings = []
        for feat, data in feature_data.items():
            if data['total_weight'] > 0:
                # Average weighted rank (lower = better)
                avg_rank = data['weighted_rank_sum'] / data['total_weight']
                # Convert to score (higher = better)
                combined_score = 1.0 / avg_rank if avg_rank > 0 else 0
            else:
                combined_score = 0
            
            # Generate reasons
            reasons = self._generate_reasons(data['scores'], data['ranks'])
            
            rankings.append(FeatureRanking(
                feature=feat,
                combined_score=round(combined_score, 4),
                rank=0,  # Will be set after sorting
                method_scores=data['scores'],
                method_ranks=data['ranks'],
                reasons=reasons
            ))
        
        # Sort by combined score (descending) and assign final ranks
        rankings.sort(key=lambda x: x.combined_score, reverse=True)
        for i, r in enumerate(rankings):
            r.rank = i + 1
        
        return rankings
    
    def _generate_reasons(
        self,
        scores: Dict[str, float],
        ranks: Dict[str, int]
    ) -> List[str]:
        """Generate human-readable reasons for feature ranking."""
        reasons = []
        
        # Check tree importance
        if 'tree_importance' in ranks and ranks['tree_importance'] <= 3:
            reasons.append("High tree-based importance")
        
        # Check mutual information
        if 'mutual_information' in ranks and ranks['mutual_information'] <= 3:
            reasons.append("Strong mutual information with target")
        
        # Check correlation
        if 'correlation' in scores and scores['correlation'] > 0.3:
            reasons.append(f"Correlation with target: {scores['correlation']:.2f}")
        
        # Check RFE
        if 'rfe' in ranks and ranks['rfe'] <= 3:
            reasons.append("Selected by RFE")
        
        # Check permutation importance
        if 'permutation_importance' in ranks and ranks['permutation_importance'] <= 3:
            reasons.append("High permutation importance")
        
        if not reasons:
            # Default reason based on overall rank
            avg_rank = sum(ranks.values()) / len(ranks) if ranks else 0
            if avg_rank <= 5:
                reasons.append("Consistently ranked high across methods")
            elif avg_rank <= 10:
                reasons.append("Moderate importance across methods")
            else:
                reasons.append("Lower importance across methods")
        
        return reasons
    
    # ========== Logging Helper Methods ==========
    
    def _log_variance_step(self, scores: List[FeatureScore], X: np.ndarray, duration: float):
        """Log variance selection step."""
        variances = [s.score for s in scores]
        low_var_count = sum(1 for v in variances if v < 0.01)
        top_features = [s.feature for s in scores[:3]]
        
        self._log_step(
            step_name="Variance Analysis",
            method="variance_threshold",
            description=f"Computed variance for {len(scores)} features to identify low-information features",
            model_info={
                "technique": "numpy.var() - sample variance",
                "threshold_suggestion": 0.01,
                "rationale": "Features with near-zero variance provide little discriminative power"
            },
            metrics={
                "min_variance": round(min(variances), 6) if variances else 0,
                "max_variance": round(max(variances), 6) if variances else 0,
                "mean_variance": round(np.mean(variances), 6) if variances else 0,
                "low_variance_features": low_var_count
            },
            findings=[
                f"Top variance features: {', '.join(top_features)}",
                f"{low_var_count} features have variance < 0.01 (potential candidates for removal)",
                f"Variance range: {min(variances):.4f} to {max(variances):.4f}" if variances else ""
            ],
            duration=duration
        )
    
    def _log_correlation_step(self, scores: List[FeatureScore], duration: float):
        """Log correlation selection step."""
        correlations = [s.score for s in scores]
        high_corr = sum(1 for c in correlations if c > 0.5)
        top_features = [f"{s.feature} ({s.score:.3f})" for s in scores[:3]]
        
        self._log_step(
            step_name="Target Correlation",
            method="pearson_correlation",
            description="Computed absolute Pearson correlation between each feature and target variable",
            model_info={
                "technique": "numpy.corrcoef() - Pearson correlation coefficient",
                "interpretation": "Higher absolute correlation suggests stronger linear relationship with target"
            },
            metrics={
                "max_correlation": round(max(correlations), 4) if correlations else 0,
                "mean_correlation": round(np.mean(correlations), 4) if correlations else 0,
                "features_corr_gt_0.5": high_corr,
                "features_corr_gt_0.3": sum(1 for c in correlations if c > 0.3)
            },
            findings=[
                f"Top correlated features: {', '.join(top_features)}",
                f"{high_corr} features show strong correlation (>0.5) with target",
                "Note: Correlation captures linear relationships only; non-linear relationships may be missed"
            ],
            duration=duration
        )
    
    def _log_mutual_info_step(self, scores: List[FeatureScore], duration: float):
        """Log mutual information selection step."""
        mi_scores = [s.score for s in scores]
        top_features = [f"{s.feature} ({s.score:.4f})" for s in scores[:3]]
        
        test_type = "mutual_info_classif" if self.problem_type == 'classification' else "mutual_info_regression"
        
        self._log_step(
            step_name="Mutual Information",
            method=test_type,
            description=f"Computed mutual information between features and target using sklearn.{test_type}",
            model_info={
                "technique": f"sklearn.feature_selection.{test_type}",
                "n_neighbors": 3,
                "random_state": 42,
                "interpretation": "MI measures dependency between variables, capturing both linear and non-linear relationships"
            },
            metrics={
                "max_mi": round(max(mi_scores), 4) if mi_scores else 0,
                "mean_mi": round(np.mean(mi_scores), 4) if mi_scores else 0,
                "zero_mi_features": sum(1 for m in mi_scores if m < 0.001)
            },
            findings=[
                f"Top MI features: {', '.join(top_features)}",
                f"{sum(1 for m in mi_scores if m < 0.001)} features show near-zero MI (potentially irrelevant)",
                "MI captures non-linear relationships that correlation may miss"
            ],
            duration=duration
        )
    
    def _log_statistical_step(self, scores: List[FeatureScore], duration: float):
        """Log statistical test selection step."""
        test_scores = [s.score for s in scores]
        top_features = [f"{s.feature}" for s in scores[:3]]
        
        if self.problem_type == 'classification':
            test_name = "Chi-squared / F-classif (ANOVA)"
            description = "Applied chi-squared test for categorical target, measures dependence between feature and target class"
        else:
            test_name = "F-regression"
            description = "Applied F-test for regression, measures linear dependency between feature and continuous target"
        
        self._log_step(
            step_name="Statistical Tests",
            method=test_name,
            description=description,
            model_info={
                "technique": test_name,
                "null_hypothesis": "Feature and target are independent",
                "interpretation": "Higher score = stronger statistical evidence of feature-target relationship"
            },
            metrics={
                "max_score": round(max(test_scores), 4) if test_scores else 0,
                "mean_score": round(np.mean(test_scores), 4) if test_scores else 0
            },
            findings=[
                f"Top statistical features: {', '.join(top_features)}",
                f"Test used: {test_name}",
                "High scores indicate statistically significant relationship with target"
            ],
            duration=duration
        )
    
    def _log_tree_step(self, scores: List[FeatureScore], X: np.ndarray, y: np.ndarray, duration: float):
        """Log tree importance selection step."""
        importances = [s.score for s in scores]
        top_features = [f"{s.feature} ({s.score:.4f})" for s in scores[:5]]
        
        model_type = "RandomForestClassifier" if self.problem_type == 'classification' else "RandomForestRegressor"
        
        self._log_step(
            step_name="Tree-Based Importance",
            method="random_forest_importance",
            description=f"Trained {model_type} and extracted Gini/variance-based feature importances",
            model_info={
                "model": model_type,
                "n_estimators": 100,
                "random_state": 42,
                "n_jobs": -1,
                "importance_type": "Mean decrease in impurity (Gini importance)",
                "training_samples": len(X),
                "n_classes": len(np.unique(y)) if self.problem_type == 'classification' else "N/A (regression)"
            },
            metrics={
                "max_importance": round(max(importances), 4) if importances else 0,
                "mean_importance": round(np.mean(importances), 4) if importances else 0,
                "features_gt_mean": sum(1 for i in importances if i > np.mean(importances)),
                "cumulative_top5": round(sum(importances[:5]), 4) if len(importances) >= 5 else sum(importances)
            },
            findings=[
                f"Top 5 important features: {', '.join(top_features)}",
                f"Top 5 features explain {sum([s.score for s in scores[:5]]):.1%} of total importance" if len(scores) >= 5 else "",
                "Tree importance can be biased toward high-cardinality features"
            ],
            duration=duration
        )
    
    def _log_permutation_step(self, scores: List[FeatureScore], X: np.ndarray, duration: float):
        """Log permutation importance selection step."""
        importances = [s.score for s in scores]
        top_features = [f"{s.feature} ({s.score:.4f})" for s in scores[:5]]
        negative_count = sum(1 for i in importances if i <= 0)
        
        model_type = "RandomForestClassifier" if self.problem_type == 'classification' else "RandomForestRegressor"
        
        self._log_step(
            step_name="Permutation Importance",
            method="permutation_importance",
            description=f"Measured importance by permuting each feature and measuring performance drop on held-out data",
            model_info={
                "model": model_type,
                "n_estimators": 50,
                "n_repeats": 10,
                "test_size": "20%",
                "random_state": 42,
                "scoring": "accuracy" if self.problem_type == 'classification' else "r2",
                "interpretation": "Measures actual predictive contribution, not just impurity reduction"
            },
            metrics={
                "max_importance": round(max(importances), 4) if importances else 0,
                "mean_importance": round(np.mean(importances), 4) if importances else 0,
                "negative_importance_features": negative_count,
                "positive_importance_features": len(importances) - negative_count
            },
            findings=[
                f"Top 5 permutation important features: {', '.join(top_features)}",
                f"{negative_count} features have zero/negative importance (removing them may improve model)",
                "Permutation importance is model-agnostic and less biased than Gini importance"
            ],
            duration=duration
        )
    
    def _log_rfe_step(self, scores: List[FeatureScore], X: np.ndarray, duration: float):
        """Log RFE selection step."""
        n_features = X.shape[1]
        n_selected = sum(1 for s in scores if s.score >= 0.5)
        top_features = [s.feature for s in scores[:5]]
        
        model_type = "RandomForestClassifier" if self.problem_type == 'classification' else "RandomForestRegressor"
        
        self._log_step(
            step_name="Recursive Feature Elimination",
            method="RFE",
            description=f"Iteratively removed least important features using {model_type} until reaching {n_features // 2} features",
            model_info={
                "estimator": model_type,
                "n_estimators": 50,
                "n_features_to_select": n_features // 2,
                "step": 1,
                "total_iterations": n_features - (n_features // 2),
                "random_state": 42
            },
            metrics={
                "original_features": n_features,
                "selected_features": n_selected,
                "eliminated_features": n_features - n_selected,
                "selection_ratio": round(n_selected / n_features, 2)
            },
            findings=[
                f"RFE selected {n_selected} of {n_features} features ({n_selected/n_features:.1%})",
                f"Top RFE features: {', '.join(top_features)}",
                f"Eliminated {n_features - n_selected} features through recursive process"
            ],
            duration=duration
        )
