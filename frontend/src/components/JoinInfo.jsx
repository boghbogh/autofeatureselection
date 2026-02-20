import { useState } from 'react';

export default function JoinInfo({ joinInfo }) {
  const [showSql, setShowSql] = useState(true);
  const [showColumns, setShowColumns] = useState(true);

  if (!joinInfo) return null;

  const { join_sql, all_columns, table_aliases } = joinInfo;

  // Group columns by table
  const columnsByTable = {};
  const columnsByType = { DIMENSION: [], FACT: [], METRIC: [], PRIMARY_KEY: [] };
  
  all_columns.forEach(col => {
    if (!columnsByTable[col.table]) {
      columnsByTable[col.table] = [];
    }
    columnsByTable[col.table].push(col);
    
    if (col.type && columnsByType[col.type]) {
      columnsByType[col.type].push(col);
    }
  });

  const totalColumns = all_columns.length;
  const numTables = Object.keys(columnsByTable).length;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">Multi-Table JOIN Analysis</h2>
      
      {/* Summary Stats */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="bg-blue-50 rounded-lg p-4">
          <div className="text-2xl font-bold text-blue-700">{numTables}</div>
          <div className="text-sm text-blue-600">Tables Joined</div>
        </div>
        <div className="bg-green-50 rounded-lg p-4">
          <div className="text-2xl font-bold text-green-700">{totalColumns}</div>
          <div className="text-sm text-green-600">Total Columns</div>
        </div>
        <div className="bg-purple-50 rounded-lg p-4">
          <div className="text-2xl font-bold text-purple-700">{columnsByType.DIMENSION.length}</div>
          <div className="text-sm text-purple-600">Dimensions</div>
        </div>
      </div>

      {/* JOIN SQL Section */}
      <div className="mb-6">
        <button
          onClick={() => setShowSql(!showSql)}
          className="flex items-center justify-between w-full text-left font-medium text-gray-900 mb-2 hover:text-blue-600"
        >
          <span className="flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
            </svg>
            Generated JOIN SQL
          </span>
          <svg 
            className={`w-5 h-5 transition-transform ${showSql ? 'rotate-180' : ''}`}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        
        {showSql && (
          <div className="relative">
            <pre className="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto text-sm font-mono">
              {join_sql}
            </pre>
            <button
              onClick={() => navigator.clipboard.writeText(join_sql)}
              className="absolute top-2 right-2 px-3 py-1 bg-gray-700 text-gray-300 text-xs rounded hover:bg-gray-600 transition-colors"
            >
              Copy
            </button>
          </div>
        )}
      </div>

      {/* All Columns Section */}
      <div>
        <button
          onClick={() => setShowColumns(!showColumns)}
          className="flex items-center justify-between w-full text-left font-medium text-gray-900 mb-2 hover:text-blue-600"
        >
          <span className="flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 10h16M4 14h16M4 18h16" />
            </svg>
            All Columns in Analysis ({totalColumns})
          </span>
          <svg 
            className={`w-5 h-5 transition-transform ${showColumns ? 'rotate-180' : ''}`}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        
        {showColumns && (
          <div className="space-y-4">
            {/* Group by Table */}
            {Object.entries(columnsByTable).map(([table, columns]) => (
              <div key={table} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-3">
                  <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                  <span className="font-semibold text-gray-900">{table}</span>
                  <span className="text-sm text-gray-500">({columns.length} columns)</span>
                </div>
                
                <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                  {columns.map((col, idx) => (
                    <div
                      key={idx}
                      className={`px-3 py-2 rounded-lg text-sm flex items-center justify-between ${
                        col.type === 'DIMENSION' 
                          ? 'bg-purple-50 text-purple-700 border border-purple-200'
                          : col.type === 'FACT'
                          ? 'bg-green-50 text-green-700 border border-green-200'
                          : col.type === 'METRIC'
                          ? 'bg-blue-50 text-blue-700 border border-blue-200'
                          : col.type === 'PRIMARY_KEY'
                          ? 'bg-yellow-50 text-yellow-700 border border-yellow-200'
                          : 'bg-gray-50 text-gray-700 border border-gray-200'
                      }`}
                    >
                      <span className="font-medium">{col.logical_name || col.column}</span>
                      <span className="text-xs opacity-75">{col.type}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
            
            {/* Summary by Type */}
            <div className="border-t border-gray-200 pt-4 mt-4">
              <div className="text-sm font-medium text-gray-700 mb-2">Column Types Summary:</div>
              <div className="flex flex-wrap gap-2">
                {columnsByType.DIMENSION.length > 0 && (
                  <span className="px-3 py-1 bg-purple-100 text-purple-700 rounded-full text-sm">
                    {columnsByType.DIMENSION.length} Dimensions
                  </span>
                )}
                {columnsByType.FACT.length > 0 && (
                  <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm">
                    {columnsByType.FACT.length} Facts
                  </span>
                )}
                {columnsByType.METRIC.length > 0 && (
                  <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm">
                    {columnsByType.METRIC.length} Metrics
                  </span>
                )}
                {columnsByType.PRIMARY_KEY.length > 0 && (
                  <span className="px-3 py-1 bg-yellow-100 text-yellow-700 rounded-full text-sm">
                    {columnsByType.PRIMARY_KEY.length} Primary Keys
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
