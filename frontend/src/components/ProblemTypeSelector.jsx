import { useState } from 'react';

const PROBLEM_TYPES = [
  {
    id: 'classification',
    name: 'Classification',
    icon: (
      <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A2 2 0 013 12V7a4 4 0 014-4z" />
      </svg>
    ),
    description: 'Predict categories or labels',
    examples: 'Churn/No-churn, Fraud detection, Spam classification, Customer segments',
    color: 'purple'
  },
  {
    id: 'regression',
    name: 'Regression',
    icon: (
      <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4v16" />
      </svg>
    ),
    description: 'Predict continuous numeric values',
    examples: 'Price prediction, Sales forecasting, Risk scoring, Demand estimation',
    color: 'blue'
  },
  {
    id: 'timeseries',
    name: 'Time Series',
    icon: (
      <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
      </svg>
    ),
    description: 'Forecast future values with temporal patterns',
    examples: 'Stock prices, Weather forecasting, Traffic prediction, Inventory levels',
    color: 'green'
  },
  {
    id: 'clustering',
    name: 'Clustering',
    icon: (
      <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
      </svg>
    ),
    description: 'Group similar records without a target',
    examples: 'Customer segmentation, Anomaly detection, Document grouping, Pattern discovery',
    color: 'orange'
  }
];

const colorClasses = {
  purple: {
    bg: 'bg-purple-50',
    border: 'border-purple-200',
    selected: 'border-purple-500 bg-purple-50 ring-2 ring-purple-500',
    icon: 'text-purple-600',
    badge: 'bg-purple-100 text-purple-700'
  },
  blue: {
    bg: 'bg-blue-50',
    border: 'border-blue-200',
    selected: 'border-blue-500 bg-blue-50 ring-2 ring-blue-500',
    icon: 'text-blue-600',
    badge: 'bg-blue-100 text-blue-700'
  },
  green: {
    bg: 'bg-green-50',
    border: 'border-green-200',
    selected: 'border-green-500 bg-green-50 ring-2 ring-green-500',
    icon: 'text-green-600',
    badge: 'bg-green-100 text-green-700'
  },
  orange: {
    bg: 'bg-orange-50',
    border: 'border-orange-200',
    selected: 'border-orange-500 bg-orange-50 ring-2 ring-orange-500',
    icon: 'text-orange-600',
    badge: 'bg-orange-100 text-orange-700'
  }
};

export default function ProblemTypeSelector({ value, onChange, suggestedType }) {
  const [selected, setSelected] = useState(value || suggestedType || '');

  function handleSelect(typeId) {
    setSelected(typeId);
    if (onChange) {
      onChange(typeId);
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-600">
          What type of ML problem are you solving?
        </p>
        {suggestedType && (
          <span className="text-xs text-gray-500">
            Suggested: <span className="font-medium capitalize">{suggestedType}</span>
          </span>
        )}
      </div>
      
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {PROBLEM_TYPES.map((type) => {
          const colors = colorClasses[type.color];
          const isSelected = selected === type.id;
          const isSuggested = suggestedType === type.id && !selected;
          
          return (
            <button
              key={type.id}
              onClick={() => handleSelect(type.id)}
              className={`relative p-4 rounded-lg border-2 text-left transition-all duration-200 hover:shadow-md ${
                isSelected 
                  ? colors.selected 
                  : `${colors.border} hover:${colors.bg}`
              }`}
            >
              {isSuggested && (
                <span className="absolute -top-2 -right-2 px-2 py-0.5 text-xs font-medium bg-yellow-100 text-yellow-800 rounded-full">
                  Suggested
                </span>
              )}
              
              <div className="flex items-start gap-3">
                <div className={`p-2 rounded-lg ${colors.bg} ${colors.icon}`}>
                  {type.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-semibold text-gray-900">{type.name}</h4>
                  <p className="text-sm text-gray-600 mt-0.5">{type.description}</p>
                  <p className="text-xs text-gray-500 mt-2 line-clamp-2">
                    <span className="font-medium">Examples:</span> {type.examples}
                  </p>
                </div>
              </div>
              
              {isSelected && (
                <div className="absolute top-2 right-2">
                  <svg className={`w-5 h-5 ${colors.icon}`} fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                </div>
              )}
            </button>
          );
        })}
      </div>
      
      {selected === 'clustering' && (
        <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-800">
          <strong>Note:</strong> Clustering doesn't require a target column. Feature selection will focus on finding features that best separate natural groupings in your data.
        </div>
      )}
      
      {selected === 'timeseries' && (
        <div className="p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-800">
          <strong>Note:</strong> For time series, ensure your data has a timestamp column. Feature selection will consider temporal patterns and lag features.
        </div>
      )}
    </div>
  );
}
