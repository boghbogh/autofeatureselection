export default function TableProfile({ profile }) {
  if (!profile) return null;

  const columns = Object.values(profile.columns);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
        <h3 className="text-lg font-semibold text-gray-900">Table Profile</h3>
        <p className="text-sm text-gray-600 mt-1">
          {profile.database}.{profile.schema}.{profile.table} - {profile.row_count.toLocaleString()} rows, {profile.column_count} columns
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Column</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Inferred</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Nulls</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Distinct</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Sample Values</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {columns.map(col => (
              <tr key={col.name} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-sm font-medium text-gray-900">{col.name}</td>
                <td className="px-4 py-3 text-sm text-gray-500">{col.data_type}</td>
                <td className="px-4 py-3">
                  <TypeBadge type={col.inferred_type} />
                </td>
                <td className="px-4 py-3 text-sm text-gray-500">
                  {col.null_percentage > 0 ? (
                    <span className={col.null_percentage > 50 ? 'text-red-600' : ''}>
                      {col.null_percentage.toFixed(1)}%
                    </span>
                  ) : (
                    <span className="text-green-600">0%</span>
                  )}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500">{col.distinct_count.toLocaleString()}</td>
                <td className="px-4 py-3 text-sm text-gray-500 max-w-xs truncate">
                  {col.sample_values.slice(0, 3).join(', ')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function TypeBadge({ type }) {
  const colors = {
    numeric: 'bg-blue-100 text-blue-700',
    categorical: 'bg-purple-100 text-purple-700',
    binary: 'bg-green-100 text-green-700',
    datetime: 'bg-yellow-100 text-yellow-700',
    text: 'bg-gray-100 text-gray-700',
    unknown: 'bg-red-100 text-red-700',
  };

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${colors[type] || colors.unknown}`}>
      {type}
    </span>
  );
}
