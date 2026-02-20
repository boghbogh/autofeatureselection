import { useState } from 'react';

export default function SqlPreview({ preview }) {
  const [showSql, setShowSql] = useState(true);
  const [showColumns, setShowColumns] = useState(false);

  if (!preview) return null;

  const { join_sql, actual_columns, tables, n_tables, n_columns } = preview;

  return (
    <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl shadow-sm border-2 border-blue-200 p-6">
      <div className="flex items-center gap-3 mb-4">
        <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <div>
          <h3 className="text-lg font-semibold text-gray-900">SQL Preview</h3>
          <p className="text-sm text-gray-600">Review the generated query before running analysis</p>
        </div>
      </div>
      
      {/* Summary Stats */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-white rounded-lg p-3 shadow-sm">
          <div className="text-xl font-bold text-blue-700">{n_tables}</div>
          <div className="text-xs text-gray-600">Tables Joined</div>
        </div>
        <div className="bg-white rounded-lg p-3 shadow-sm">
          <div className="text-xl font-bold text-green-700">{n_columns}</div>
          <div className="text-xs text-gray-600">Total Columns</div>
        </div>
      </div>

      {/* SQL Section */}
      <div className="mb-4">
        <button
          onClick={() => setShowSql(!showSql)}
          className="flex items-center justify-between w-full text-left font-medium text-gray-900 mb-2 hover:text-blue-600"
        >
          <span className="flex items-center gap-2 text-sm">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
            </svg>
            Generated JOIN SQL
          </span>
          <svg 
            className={`w-4 h-4 transition-transform ${showSql ? 'rotate-180' : ''}`}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        
        {showSql && (
          <div className="relative">
            <pre className="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto text-xs font-mono leading-relaxed">
              {join_sql}
            </pre>
            <button
              onClick={() => {
                navigator.clipboard.writeText(join_sql);
              }}
              className="absolute top-2 right-2 px-2 py-1 bg-gray-700 text-gray-300 text-xs rounded hover:bg-gray-600 transition-colors"
            >
              Copy
            </button>
          </div>
        )}
      </div>

      {/* Columns Section */}
      <div>
        <button
          onClick={() => setShowColumns(!showColumns)}
          className="flex items-center justify-between w-full text-left font-medium text-gray-900 mb-2 hover:text-blue-600"
        >
          <span className="flex items-center gap-2 text-sm">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 10h16M4 14h16M4 18h16" />
            </svg>
            Available Columns ({n_columns})
          </span>
          <svg 
            className={`w-4 h-4 transition-transform ${showColumns ? 'rotate-180' : ''}`}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        
        {showColumns && (
          <div className="bg-white rounded-lg p-4 max-h-60 overflow-y-auto">
            <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
              {actual_columns.map((col, idx) => (
                <div
                  key={idx}
                  className="px-3 py-1.5 bg-gray-50 text-gray-700 rounded text-xs border border-gray-200 truncate"
                  title={col}
                >
                  {col}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Tables Info */}
      {tables && tables.length > 0 && (
        <div className="mt-4 pt-4 border-t border-blue-200">
          <div className="text-xs text-gray-600 mb-2">Tables in query:</div>
          <div className="flex flex-wrap gap-1">
            {tables.map(t => (
              <span key={t} className="px-2 py-1 bg-white text-blue-700 rounded text-xs font-medium shadow-sm">
                {t}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
