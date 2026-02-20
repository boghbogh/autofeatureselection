export default function FeatureResults({ result }) {
  if (!result) return null;

  const { rankings, problem_type, target_column, n_features_analyzed, n_samples_used } = result;

  return (
    <div className="space-y-6">
      {/* Summary */}
      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-6 border border-blue-100">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Analysis Summary</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">{n_features_analyzed}</div>
            <div className="text-sm text-gray-600">Features Analyzed</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-indigo-600">{n_samples_used.toLocaleString()}</div>
            <div className="text-sm text-gray-600">Samples Used</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-600 capitalize">{problem_type}</div>
            <div className="text-sm text-gray-600">Problem Type</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600">{target_column}</div>
            <div className="text-sm text-gray-600">Target Column</div>
          </div>
        </div>
      </div>

      {/* Feature Rankings */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
          <h3 className="text-lg font-semibold text-gray-900">Feature Rankings</h3>
          <p className="text-sm text-gray-600 mt-1">Features ranked by importance across multiple selection methods</p>
        </div>
        <div className="divide-y divide-gray-100">
          {rankings.map((feature, idx) => (
            <FeatureCard key={feature.feature} feature={feature} index={idx} />
          ))}
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ feature, index }) {
  const maxScore = 1;
  const scorePercent = Math.min(100, (feature.combined_score / maxScore) * 100);
  
  const rankColors = {
    1: 'bg-yellow-400',
    2: 'bg-gray-300',
    3: 'bg-amber-600',
  };

  return (
    <div className="p-4 hover:bg-gray-50 transition-colors">
      <div className="flex items-start gap-4">
        {/* Rank Badge */}
        <div className={`flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-white font-bold ${rankColors[feature.rank] || 'bg-gray-400'}`}>
          {feature.rank}
        </div>
        
        {/* Feature Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h4 className="text-base font-semibold text-gray-900 truncate">{feature.feature}</h4>
            <span className="text-sm text-gray-500">
              Score: {feature.combined_score.toFixed(4)}
            </span>
          </div>
          
          {/* Score Bar */}
          <div className="w-full bg-gray-200 rounded-full h-2 mb-2">
            <div 
              className="bg-gradient-to-r from-blue-500 to-indigo-500 h-2 rounded-full transition-all duration-500"
              style={{ width: `${scorePercent}%` }}
            />
          </div>
          
          {/* Reasons */}
          <div className="flex flex-wrap gap-2">
            {feature.reasons.map((reason, i) => (
              <span 
                key={i}
                className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-700"
              >
                {reason}
              </span>
            ))}
          </div>
          
          {/* Method Scores */}
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
            {Object.entries(feature.method_ranks).map(([method, rank]) => (
              <span key={method}>
                {method.replace('_', ' ')}: #{rank}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
