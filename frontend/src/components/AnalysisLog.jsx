import { useState } from 'react';

export default function AnalysisLog({ log }) {
  const [expandedSteps, setExpandedSteps] = useState(new Set());
  const [showAll, setShowAll] = useState(false);

  if (!log || log.length === 0) return null;

  function toggleStep(stepNumber) {
    const newExpanded = new Set(expandedSteps);
    if (newExpanded.has(stepNumber)) {
      newExpanded.delete(stepNumber);
    } else {
      newExpanded.add(stepNumber);
    }
    setExpandedSteps(newExpanded);
  }

  function toggleAll() {
    if (showAll) {
      setExpandedSteps(new Set());
    } else {
      setExpandedSteps(new Set(log.map(s => s.step_number)));
    }
    setShowAll(!showAll);
  }

  const totalDuration = log.reduce((sum, step) => sum + (step.duration_seconds || 0), 0);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 bg-gradient-to-r from-gray-50 to-slate-50">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
              <svg className="w-5 h-5 text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
              </svg>
              Analysis Log
            </h3>
            <p className="text-sm text-gray-600 mt-1">
              {log.length} steps completed in {totalDuration.toFixed(2)}s
            </p>
          </div>
          <button
            onClick={toggleAll}
            className="px-3 py-1.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            {showAll ? 'Collapse All' : 'Expand All'}
          </button>
        </div>
      </div>

      <div className="divide-y divide-gray-100">
        {log.map((step) => (
          <StepCard
            key={step.step_number}
            step={step}
            isExpanded={expandedSteps.has(step.step_number)}
            onToggle={() => toggleStep(step.step_number)}
          />
        ))}
      </div>
    </div>
  );
}

function StepCard({ step, isExpanded, onToggle }) {
  const getStepIcon = (method) => {
    const icons = {
      setup: '🚀',
      preprocessing: '🔧',
      variance_threshold: '📊',
      pearson_correlation: '🔗',
      mutual_info_classif: '🧠',
      mutual_info_regression: '🧠',
      'Chi-squared / F-classif (ANOVA)': '📈',
      'F-regression': '📈',
      random_forest_importance: '🌲',
      permutation_importance: '🔀',
      RFE: '✂️',
      rank_aggregation: '🏆'
    };
    return icons[method] || '📋';
  };

  return (
    <div className="hover:bg-gray-50 transition-colors">
      <button
        onClick={onToggle}
        className="w-full px-6 py-4 text-left flex items-start gap-4"
      >
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center text-lg">
          {getStepIcon(step.method)}
        </div>
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-gray-500">Step {step.step_number}</span>
            <span className="text-xs text-gray-400">•</span>
            <span className="text-xs text-gray-500">{step.duration_seconds.toFixed(3)}s</span>
          </div>
          <h4 className="font-semibold text-gray-900 mt-0.5">{step.step_name}</h4>
          <p className="text-sm text-gray-600 mt-1">{step.description}</p>
        </div>
        
        <svg
          className={`w-5 h-5 text-gray-400 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isExpanded && (
        <div className="px-6 pb-4 pl-18 ml-12 border-l-2 border-gray-200 space-y-4">
          {/* Model Info */}
          {Object.keys(step.model_info || {}).length > 0 && (
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Model Configuration
              </h5>
              <div className="bg-gray-50 rounded-lg p-3 text-sm">
                <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
                  {Object.entries(step.model_info).map(([key, value]) => (
                    <div key={key} className="flex flex-col">
                      <dt className="text-gray-500 text-xs">{formatKey(key)}</dt>
                      <dd className="text-gray-900 font-mono text-xs break-all">
                        {formatValue(value)}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            </div>
          )}

          {/* Metrics */}
          {Object.keys(step.metrics || {}).length > 0 && (
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
                Metrics
              </h5>
              <div className="flex flex-wrap gap-2">
                {Object.entries(step.metrics).map(([key, value]) => (
                  <div key={key} className="px-3 py-1.5 bg-blue-50 border border-blue-100 rounded-lg">
                    <span className="text-xs text-blue-600">{formatKey(key)}:</span>
                    <span className="text-sm font-semibold text-blue-900 ml-1">
                      {typeof value === 'number' ? value.toLocaleString() : String(value)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Findings */}
          {(step.findings || []).filter(f => f).length > 0 && (
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
                Key Findings
              </h5>
              <ul className="space-y-1">
                {step.findings.filter(f => f).map((finding, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-gray-700">
                    <span className="text-green-500 mt-1">✓</span>
                    {finding}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function formatKey(key) {
  return key
    .replace(/_/g, ' ')
    .replace(/([A-Z])/g, ' $1')
    .replace(/^./, str => str.toUpperCase())
    .trim();
}

function formatValue(value) {
  if (typeof value === 'object' && value !== null) {
    if (Array.isArray(value)) {
      return value.join(', ');
    }
    return JSON.stringify(value, null, 2);
  }
  return String(value);
}
