import { useState, useEffect } from 'react';
import TableSelector from './components/TableSelector';
import TableProfile from './components/TableProfile';
import FeatureResults from './components/FeatureResults';
import ProblemTypeSelector from './components/ProblemTypeSelector';
import TargetColumnSelector from './components/TargetColumnSelector';
import AnalysisLog from './components/AnalysisLog';
import JoinInfo from './components/JoinInfo';
import SqlPreview from './components/SqlPreview';
import { analyzeTable, testConnection } from './services/api';

const APP_VERSION = '2.1';

export default function App() {
  const [tableSelection, setTableSelection] = useState(null);
  const [goal, setGoal] = useState('');
  const [problemType, setProblemType] = useState('');
  const [targetSelection, setTargetSelection] = useState({ table: null, column: '' });
  const [topK, setTopK] = useState(10);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [results, setResults] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState(null);
  const [multiTableMode, setMultiTableMode] = useState(false);
  const [llmSuggestions, setLlmSuggestions] = useState(null);
  const [llmLoading, setLlmLoading] = useState(false);
  const [sqlPreview, setSqlPreview] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  // Auto-generate SQL preview when semantic view is selected
  useEffect(() => {
    const semanticView = tableSelection?.semanticView;
    const sourceType = tableSelection?.sourceType;
    
    if (sourceType === 'semantic_view' && semanticView && tableSelection?.database && tableSelection?.schema) {
      generateSqlPreview();
    } else {
      setSqlPreview(null);
    }
  }, [tableSelection]);

  async function generateSqlPreview() {
    setPreviewLoading(true);
    try {
      const res = await fetch('/api/preview-join', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          database: tableSelection.database,
          schema: tableSelection.schema,
          semantic_view: tableSelection.semanticView,
          sample_size: 10000
        })
      });
      
      const data = await res.json();
      if (data.success) {
        setSqlPreview(data);
      } else {
        console.error('Preview error:', data.error);
        setSqlPreview(null);
      }
    } catch (err) {
      console.error('Preview fetch error:', err);
      setSqlPreview(null);
    }
    setPreviewLoading(false);
  }

  async function checkConnection() {
    try {
      const data = await testConnection();
      setConnectionStatus(data);
    } catch (err) {
      setConnectionStatus({ success: false, error: err.message });
    }
  }

  async function getLLMSuggestions() {
    if (!goal.trim()) {
      return;
    }
    
    setLlmLoading(true);
    setLlmSuggestions(null);
    
    try {
      const res = await fetch('/api/llm-suggestions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          goal,
          problem_type: problemType,
          tables: tableSelection?.tables || [],
          columns: [] // Will be populated by backend if needed
        })
      });
      
      const data = await res.json();
      if (data.success) {
        setLlmSuggestions(data.suggestions);
      } else {
        setLlmSuggestions(`Error: ${data.error}`);
      }
    } catch (err) {
      setLlmSuggestions(`Error: ${err.message}`);
    }
    
    setLlmLoading(false);
  }

  async function handleAnalyze() {
    const tables = tableSelection?.tables || [];
    const semanticView = tableSelection?.semanticView;
    const sourceType = tableSelection?.sourceType || 'tables';
    const targetTable = targetSelection?.table;
    const targetColumn = targetSelection?.column;
    
    // Validate source selection
    if (sourceType === 'tables' && tables.length === 0) {
      setError('Please select at least one table');
      return;
    }
    
    if (sourceType === 'semantic_view' && !semanticView) {
      setError('Please select a semantic view');
      return;
    }

    if (!problemType) {
      setError('Please select a problem type (Classification, Regression, etc.)');
      return;
    }
    
    // Target column is required for non-clustering problems
    if (problemType !== 'clustering' && !targetColumn) {
      setError('Please select a target column for this problem type');
      return;
    }

    setLoading(true);
    setError(null);
    setResults(null);

    try {
      const data = await analyzeTable({
        database: tableSelection.database,
        schema: tableSelection.schema,
        table: sourceType === 'tables' ? tables[0] : (targetTable?.physical_name || null),
        tables: sourceType === 'tables' ? tables : (targetTable ? [targetTable.physical_name] : []),
        semantic_view: sourceType === 'semantic_view' ? semanticView : null,
        goal: goal || 'Feature selection analysis',
        problem_type: problemType,
        target_column: targetColumn || undefined,
        target_table: targetTable?.physical_name || undefined,
        top_k: topK
      });

      if (data.error) {
        setError(data.error);
      } else {
        setResults(data);
      }
    } catch (err) {
      setError(err.message);
    }

    setLoading(false);
  }

  const selectedTables = tableSelection?.tables || [];
  const semanticView = tableSelection?.semanticView;
  const sourceType = tableSelection?.sourceType || 'tables';
  const requiresTarget = problemType && problemType !== 'clustering';
  
  // Check if we have a valid source selected
  const hasValidSource = sourceType === 'tables' 
    ? selectedTables.length > 0 
    : !!semanticView;

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header with Version */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div>
                <h1 className="text-2xl font-bold text-gray-900">AutoFeature</h1>
                <p className="text-sm text-gray-600">Automated Feature Selection for ML</p>
              </div>
              <span className="px-2 py-1 bg-blue-100 text-blue-700 text-xs font-semibold rounded-full">
                v{APP_VERSION}
              </span>
            </div>
            <button
              onClick={checkConnection}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              Test Connection
            </button>
          </div>
          {connectionStatus && (
            <div className={`mt-2 p-2 rounded text-sm ${connectionStatus.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'}`}>
              {connectionStatus.success 
                ? `Connected as ${connectionStatus.user} (${connectionStatus.role})`
                : `Connection failed: ${connectionStatus.error}`
              }
            </div>
          )}
        </div>
      </header>

      {/* Single Column Layout */}
      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-6">
          
          {/* 1. Table / Semantic View Selection */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">1. Select Table / Semantic View</h2>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={multiTableMode}
                  onChange={(e) => {
                    setMultiTableMode(e.target.checked);
                    setTableSelection(null);
                    setTargetSelection({ table: null, column: '' });
                  }}
                  className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                />
                <span className="text-sm text-gray-600">Multi-table mode</span>
              </label>
            </div>
            <TableSelector 
              onSelect={(sel) => {
                setTableSelection(sel);
                setTargetSelection({ table: null, column: '' }); // Reset target when source changes
              }} 
              multiSelect={multiTableMode}
            />
          </div>

          {/* 2. Goal Input with LLM Suggestions */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">2. Describe Your Goal</h2>
            <textarea
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              placeholder="e.g., 'Predict customer churn', 'Forecast sales revenue', 'Classify fraud transactions'"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none"
              rows={3}
            />
            <div className="mt-3 flex items-center justify-between">
              <p className="text-xs text-gray-500">
                Describe what you want to predict. This helps identify the target column and problem type.
              </p>
              <button
                onClick={getLLMSuggestions}
                disabled={!goal.trim() || llmLoading}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-purple-700 bg-purple-50 border border-purple-200 rounded-lg hover:bg-purple-100 focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {llmLoading ? (
                  <>
                    <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Getting suggestions...
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                    </svg>
                    Get AI Suggestions
                  </>
                )}
              </button>
            </div>
            
            {/* LLM Suggestions Display */}
            {llmSuggestions && (
              <div className="mt-4 p-4 bg-purple-50 border border-purple-200 rounded-lg">
                <div className="flex items-start justify-between mb-2">
                  <h4 className="text-sm font-semibold text-purple-800 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                    </svg>
                    AI Feature Engineering Suggestions
                  </h4>
                  <button 
                    onClick={() => setLlmSuggestions(null)}
                    className="text-purple-500 hover:text-purple-700"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
                <div className="text-sm text-purple-900 whitespace-pre-wrap">
                  {llmSuggestions}
                </div>
              </div>
            )}
          </div>

          {/* 3. Problem Type Selection */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">3. Problem Type</h2>
            <ProblemTypeSelector 
              value={problemType}
              onChange={(type) => {
                setProblemType(type);
                if (type === 'clustering') {
                  setTargetSelection({ table: null, column: '' });
                }
              }}
              suggestedType={results?.problem_type}
            />
          </div>

          {/* 4. Target Column & Options */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">4. Options</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <TargetColumnSelector
                database={tableSelection?.database}
                schema={tableSelection?.schema}
                tables={selectedTables}
                semanticView={semanticView}
                sourceType={sourceType}
                value={targetSelection?.column}
                onChange={setTargetSelection}
                required={requiresTarget}
                disabled={problemType === 'clustering'}
              />
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Top Features to Show
                </label>
                <input
                  type="number"
                  value={topK}
                  onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
                  min={1}
                  max={100}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
          </div>

          {/* SQL Preview (for semantic views) */}
          {previewLoading && (
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 text-center">
              <div className="flex items-center justify-center gap-2 text-gray-600">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Generating SQL preview...
              </div>
            </div>
          )}
          {sqlPreview && <SqlPreview preview={sqlPreview} />}

          {/* Analyze Button */}
          <button
            onClick={handleAnalyze}
            disabled={loading || !hasValidSource || !problemType || (requiresTarget && !targetSelection?.column)}
            className="w-full py-4 px-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-xl shadow-lg hover:from-blue-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 text-lg"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Analyzing...
              </span>
            ) : (
              'Run Feature Selection'
            )}
          </button>

          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
              {error}
            </div>
          )}

          {/* Results Section */}
          {results ? (
            <>
              {/* Analysis Summary */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <h2 className="text-lg font-semibold text-gray-900">Analysis Results</h2>
                    <p className="text-sm text-gray-600 mt-1">Goal: "{results.goal}"</p>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                    results.problem_type === 'classification' 
                      ? 'bg-purple-100 text-purple-700' 
                      : results.problem_type === 'regression'
                      ? 'bg-blue-100 text-blue-700'
                      : results.problem_type === 'timeseries'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-orange-100 text-orange-700'
                  }`}>
                    {results.problem_type}
                  </span>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span className="text-sm text-gray-600">Target:</span>
                  <span className="px-2 py-1 bg-green-100 text-green-700 rounded text-sm font-medium">
                    {results.target_column}
                  </span>
                  {results.target_table && (
                    <>
                      <span className="text-sm text-gray-600 ml-2">from table:</span>
                      <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-sm font-medium">
                        {results.target_table}
                      </span>
                    </>
                  )}
                  {results.suggested_targets?.length > 1 && (
                    <>
                      <span className="text-sm text-gray-600 ml-2">Other suggestions:</span>
                      {results.suggested_targets.slice(1).map(t => (
                        <span key={t} className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-sm">
                          {t}
                        </span>
                      ))}
                    </>
                  )}
                </div>
                {results.table_info?.tables && results.table_info.tables.length > 1 && (
                  <div className="mt-3 pt-3 border-t border-gray-100">
                    <span className="text-sm text-gray-600">Tables analyzed:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {results.table_info.tables.map(t => (
                        <span key={t} className="px-2 py-0.5 bg-indigo-50 text-indigo-700 rounded text-xs">
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* JOIN Information (for semantic views) */}
              {results.join_info && <JoinInfo joinInfo={results.join_info} />}

              {/* Feature Rankings */}
              <FeatureResults result={results.feature_selection} />

              {/* Table Profile */}
              <TableProfile profile={results.profile} />

              {/* Analysis Log (Verbose Output) - At the Bottom */}
              {results.feature_selection?.analysis_log && (
                <AnalysisLog log={results.feature_selection.analysis_log} />
              )}
            </>
          ) : (
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
              <div className="text-gray-400 mb-4">
                <svg className="mx-auto h-16 w-16" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                </svg>
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No Analysis Yet</h3>
              <p className="text-gray-500 max-w-sm mx-auto">
                Select tables or a semantic view, describe your ML goal, choose a problem type, and click "Run Feature Selection" to get started.
              </p>
              
              {/* Quick start guide */}
              <div className="mt-8 text-left max-w-md mx-auto">
                <h4 className="text-sm font-semibold text-gray-700 mb-3">Quick Start:</h4>
                <ol className="space-y-2 text-sm text-gray-600">
                  <li className="flex items-start gap-2">
                    <span className="flex-shrink-0 w-5 h-5 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center text-xs font-medium">1</span>
                    Select tables or a semantic view from your Snowflake database
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="flex-shrink-0 w-5 h-5 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center text-xs font-medium">2</span>
                    Describe your ML goal (e.g., "predict customer churn")
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="flex-shrink-0 w-5 h-5 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center text-xs font-medium">3</span>
                    Choose your problem type and select a target column
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="flex-shrink-0 w-5 h-5 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center text-xs font-medium">4</span>
                    Click "Run Feature Selection" to analyze your data
                  </li>
                </ol>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
