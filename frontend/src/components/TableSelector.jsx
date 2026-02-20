import { useState, useEffect } from 'react';
import { getDatabases, getSchemas, getTables, getSemanticViews } from '../services/api';

export default function TableSelector({ onSelect, multiSelect = false }) {
  const [databases, setDatabases] = useState([]);
  const [schemas, setSchemas] = useState([]);
  const [tables, setTables] = useState([]);
  const [semanticViews, setSemanticViews] = useState([]);
  const [sourceType, setSourceType] = useState('tables'); // 'tables' or 'semantic_view'
  const [selected, setSelected] = useState({ 
    database: '', 
    schema: '', 
    tables: [],
    semanticView: ''
  });
  const [loading, setLoading] = useState({ 
    databases: false, 
    schemas: false, 
    tables: false,
    semanticViews: false 
  });

  useEffect(() => {
    loadDatabases();
  }, []);

  async function loadDatabases() {
    setLoading(l => ({ ...l, databases: true }));
    try {
      const data = await getDatabases();
      setDatabases(data.databases || []);
    } catch (err) {
      console.error('Failed to load databases:', err);
    }
    setLoading(l => ({ ...l, databases: false }));
  }

  async function handleDatabaseChange(database) {
    setSelected({ database, schema: '', tables: [], semanticView: '' });
    setSchemas([]);
    setTables([]);
    setSemanticViews([]);
    if (!database) return;

    setLoading(l => ({ ...l, schemas: true }));
    try {
      const data = await getSchemas(database);
      setSchemas(data.schemas || []);
    } catch (err) {
      console.error('Failed to load schemas:', err);
    }
    setLoading(l => ({ ...l, schemas: false }));
  }

  async function handleSchemaChange(schema) {
    setSelected(s => ({ ...s, schema, tables: [], semanticView: '' }));
    setTables([]);
    setSemanticViews([]);
    if (!schema) return;

    // Load both tables and semantic views
    setLoading(l => ({ ...l, tables: true, semanticViews: true }));
    try {
      const [tablesData, svData] = await Promise.all([
        getTables(selected.database, schema),
        getSemanticViews(selected.database, schema)
      ]);
      setTables(tablesData.tables || []);
      setSemanticViews(svData.semantic_views || []);
    } catch (err) {
      console.error('Failed to load tables/semantic views:', err);
    }
    setLoading(l => ({ ...l, tables: false, semanticViews: false }));
  }

  function handleSourceTypeChange(type) {
    setSourceType(type);
    // Clear selections when switching
    setSelected(s => ({ ...s, tables: [], semanticView: '' }));
    if (onSelect) {
      onSelect({
        database: selected.database,
        schema: selected.schema,
        table: '',
        tables: [],
        semanticView: null,
        sourceType: type
      });
    }
  }

  function handleTableToggle(table) {
    let newTables;
    if (multiSelect) {
      if (selected.tables.includes(table)) {
        newTables = selected.tables.filter(t => t !== table);
      } else {
        newTables = [...selected.tables, table];
      }
    } else {
      newTables = [table];
    }
    
    const newSelection = { ...selected, tables: newTables, semanticView: '' };
    setSelected(newSelection);
    
    if (onSelect) {
      onSelect({
        database: newSelection.database,
        schema: newSelection.schema,
        table: newTables[0] || '',
        tables: newTables,
        semanticView: null,
        sourceType: 'tables'
      });
    }
  }

  function handleSemanticViewChange(sv) {
    const newSelection = { ...selected, semanticView: sv, tables: [] };
    setSelected(newSelection);
    
    if (onSelect) {
      onSelect({
        database: newSelection.database,
        schema: newSelection.schema,
        table: '',
        tables: [],
        semanticView: sv || null,
        sourceType: 'semantic_view'
      });
    }
  }

  function handleSelectAll() {
    const newTables = selected.tables.length === tables.length ? [] : [...tables];
    const newSelection = { ...selected, tables: newTables };
    setSelected(newSelection);
    
    if (onSelect) {
      onSelect({
        database: newSelection.database,
        schema: newSelection.schema,
        table: newTables[0] || '',
        tables: newTables,
        semanticView: null,
        sourceType: 'tables'
      });
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Database</label>
        <select
          value={selected.database}
          onChange={(e) => handleDatabaseChange(e.target.value)}
          disabled={loading.databases}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white disabled:bg-gray-100"
        >
          <option value="">Select database...</option>
          {databases.map(db => (
            <option key={db} value={db}>{db}</option>
          ))}
        </select>
        {loading.databases && <span className="text-sm text-gray-500 mt-1">Loading...</span>}
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Schema</label>
        <select
          value={selected.schema}
          onChange={(e) => handleSchemaChange(e.target.value)}
          disabled={!selected.database || loading.schemas}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white disabled:bg-gray-100"
        >
          <option value="">Select schema...</option>
          {schemas.map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        {loading.schemas && <span className="text-sm text-gray-500 mt-1">Loading...</span>}
      </div>

      {/* Source Type Radio Buttons */}
      {selected.schema && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Source Type</label>
          <div className="flex gap-4">
            <label className={`flex items-center gap-2 px-4 py-2 rounded-lg border cursor-pointer transition-colors ${
              sourceType === 'tables' 
                ? 'border-blue-500 bg-blue-50 text-blue-700' 
                : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
            }`}>
              <input
                type="radio"
                name="sourceType"
                value="tables"
                checked={sourceType === 'tables'}
                onChange={() => handleSourceTypeChange('tables')}
                className="w-4 h-4 text-blue-600"
              />
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              <span className="text-sm font-medium">Tables</span>
              <span className="text-xs text-gray-500">({tables.length})</span>
            </label>
            
            <label className={`flex items-center gap-2 px-4 py-2 rounded-lg border cursor-pointer transition-colors ${
              sourceType === 'semantic_view' 
                ? 'border-purple-500 bg-purple-50 text-purple-700' 
                : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
            }`}>
              <input
                type="radio"
                name="sourceType"
                value="semantic_view"
                checked={sourceType === 'semantic_view'}
                onChange={() => handleSourceTypeChange('semantic_view')}
                className="w-4 h-4 text-purple-600"
              />
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" />
              </svg>
              <span className="text-sm font-medium">Semantic View</span>
              <span className="text-xs text-gray-500">({semanticViews.length})</span>
            </label>
          </div>
        </div>
      )}

      {/* Tables Selection */}
      {sourceType === 'tables' && selected.schema && (
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="block text-sm font-medium text-gray-700">
              {multiSelect ? 'Tables' : 'Table'}
              {multiSelect && selected.tables.length > 0 && (
                <span className="ml-2 text-blue-600">({selected.tables.length} selected)</span>
              )}
            </label>
            {multiSelect && tables.length > 0 && (
              <button
                onClick={handleSelectAll}
                className="text-xs text-blue-600 hover:text-blue-800"
              >
                {selected.tables.length === tables.length ? 'Deselect All' : 'Select All'}
              </button>
            )}
          </div>
          
          {!multiSelect ? (
            <select
              value={selected.tables[0] || ''}
              onChange={(e) => handleTableToggle(e.target.value)}
              disabled={!selected.schema || loading.tables}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white disabled:bg-gray-100"
            >
              <option value="">Select table...</option>
              {tables.map(t => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          ) : (
            <div className={`border border-gray-300 rounded-lg overflow-hidden ${
              !selected.schema || loading.tables ? 'bg-gray-100' : 'bg-white'
            }`}>
              {loading.tables ? (
                <div className="p-3 text-sm text-gray-500">Loading tables...</div>
              ) : tables.length === 0 ? (
                <div className="p-3 text-sm text-gray-500">No tables found</div>
              ) : (
                <div className="max-h-48 overflow-y-auto">
                  {tables.map(table => (
                    <label
                      key={table}
                      className={`flex items-center gap-3 px-3 py-2 hover:bg-gray-50 cursor-pointer border-b border-gray-100 last:border-0 ${
                        selected.tables.includes(table) ? 'bg-blue-50' : ''
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={selected.tables.includes(table)}
                        onChange={() => handleTableToggle(table)}
                        className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="text-sm text-gray-900">{table}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>
          )}
          
          {multiSelect && selected.tables.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {selected.tables.map(table => (
                <span
                  key={table}
                  className="inline-flex items-center gap-1 px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded-full"
                >
                  {table}
                  <button
                    onClick={() => handleTableToggle(table)}
                    className="hover:text-blue-900"
                  >
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Semantic View Selection */}
      {sourceType === 'semantic_view' && selected.schema && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Semantic View</label>
          <select
            value={selected.semanticView}
            onChange={(e) => handleSemanticViewChange(e.target.value)}
            disabled={loading.semanticViews}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-purple-500 bg-white disabled:bg-gray-100"
          >
            <option value="">Select semantic view...</option>
            {semanticViews.map(sv => (
              <option key={sv.name} value={sv.name}>{sv.name}</option>
            ))}
          </select>
          {loading.semanticViews && <span className="text-sm text-gray-500 mt-1">Loading...</span>}
          {!loading.semanticViews && semanticViews.length === 0 && (
            <p className="text-sm text-gray-500 mt-1">No semantic views found in this schema</p>
          )}
          {selected.semanticView && (
            <div className="mt-2 p-2 bg-purple-50 rounded border border-purple-200">
              <p className="text-sm text-purple-700">
                Using semantic view: <span className="font-medium">{selected.semanticView}</span>
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
