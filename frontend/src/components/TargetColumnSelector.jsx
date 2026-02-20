import { useState, useEffect } from 'react';

export default function TargetColumnSelector({ 
  database, 
  schema, 
  tables, 
  semanticView,
  sourceType,
  value, 
  onChange, 
  required = false,
  disabled = false 
}) {
  const [availableTables, setAvailableTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState(null);
  const [columns, setColumns] = useState([]);
  const [loadingTables, setLoadingTables] = useState(false);
  const [loadingColumns, setLoadingColumns] = useState(false);
  const [error, setError] = useState(null);

  // Load available tables when source changes
  useEffect(() => {
    if (database && schema) {
      if (sourceType === 'tables' && tables?.length > 0) {
        // Use the tables selected in the top section
        const tableList = tables.map(t => ({ logical_name: t, physical_name: t }));
        setAvailableTables(tableList);
        setSelectedTable(null);
        setColumns([]);
        onChange({ table: null, column: '' });
      } else if (sourceType === 'semantic_view' && semanticView) {
        // Get tables from semantic view
        loadTablesFromSemanticView();
      } else {
        setAvailableTables([]);
        setSelectedTable(null);
        setColumns([]);
      }
    } else {
      setAvailableTables([]);
      setSelectedTable(null);
      setColumns([]);
    }
  }, [database, schema, JSON.stringify(tables), semanticView, sourceType]);

  // Load columns when table is selected
  useEffect(() => {
    if (selectedTable && database && schema) {
      loadColumnsForTable(selectedTable);
    } else {
      setColumns([]);
    }
  }, [selectedTable, database, schema]);

  async function loadTablesFromSemanticView() {
    setLoadingTables(true);
    setError(null);
    
    try {
      const res = await fetch('/api/semantic-view-tables', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          database,
          schema,
          semantic_view: semanticView
        })
      });
      
      const data = await res.json();
      if (data.tables && data.tables.length > 0) {
        setAvailableTables(data.tables);
      } else {
        // Fallback: just use the semantic view name as a "table"
        setAvailableTables([{ logical_name: semanticView, physical_name: semanticView }]);
      }
    } catch (err) {
      setError('Failed to load tables from semantic view');
      setAvailableTables([{ logical_name: semanticView, physical_name: semanticView }]);
    }
    
    setLoadingTables(false);
  }

  async function loadColumnsForTable(tableInfo) {
    setLoadingColumns(true);
    setError(null);
    
    try {
      const res = await fetch('/api/table-columns', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          database,
          schema,
          table: tableInfo.physical_name,
          is_semantic_view: sourceType === 'semantic_view',
          semantic_view_name: sourceType === 'semantic_view' ? semanticView : null,
          logical_table_name: tableInfo.logical_name
        })
      });
      
      const data = await res.json();
      if (data.error) {
        setError(data.error);
        setColumns([]);
      } else {
        setColumns(data.columns || []);
      }
    } catch (err) {
      setError('Failed to load columns');
      setColumns([]);
    }
    
    setLoadingColumns(false);
  }

  function handleTableChange(tableLogicalName) {
    if (!tableLogicalName) {
      setSelectedTable(null);
      onChange({ table: null, column: '' });
      return;
    }
    
    const tableInfo = availableTables.find(t => t.logical_name === tableLogicalName);
    setSelectedTable(tableInfo);
    onChange({ table: tableInfo, column: '' }); // Reset column selection when table changes
  }

  function handleColumnChange(column) {
    onChange({ table: selectedTable, column });
  }

  const hasSource = sourceType === 'tables' ? tables?.length > 0 : !!semanticView;

  return (
    <div className="space-y-3">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Target Table
          {required && <span className="text-red-500 ml-1">*</span>}
        </label>
        
        <select
          value={selectedTable?.logical_name || ''}
          onChange={(e) => handleTableChange(e.target.value)}
          disabled={disabled || loadingTables || !hasSource || availableTables.length === 0}
          className={`w-full px-3 py-2 border rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white disabled:bg-gray-100 ${
            required && !selectedTable && hasSource ? 'border-orange-300' : 'border-gray-300'
          }`}
        >
          <option value="">
            {loadingTables ? 'Loading tables...' : 
             !hasSource ? 'Select a table or semantic view first' :
             availableTables.length === 0 ? 'No tables available' :
             'Select table...'}
          </option>
          {availableTables.map(table => (
            <option key={table.logical_name} value={table.logical_name}>
              {table.logical_name}
              {table.physical_name !== table.logical_name && ` (${table.physical_name})`}
            </option>
          ))}
        </select>
        
        {sourceType === 'semantic_view' && availableTables.length > 0 && (
          <p className="text-xs text-gray-500 mt-1">
            {availableTables.length} logical table(s) found in semantic view
          </p>
        )}
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Target Column
          {required && <span className="text-red-500 ml-1">*</span>}
        </label>
        
        <select
          value={value || ''}
          onChange={(e) => handleColumnChange(e.target.value)}
          disabled={disabled || loadingColumns || !selectedTable || columns.length === 0}
          className={`w-full px-3 py-2 border rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white disabled:bg-gray-100 ${
            required && !value && selectedTable ? 'border-orange-300' : 'border-gray-300'
          }`}
        >
          <option value="">
            {loadingColumns ? 'Loading columns...' : 
             !selectedTable ? 'Select a table first' :
             columns.length === 0 ? 'No columns found' :
             'Select column...'}
          </option>
          {columns.map(col => (
            <option key={col.name} value={col.name}>
              {col.name} {col.dtype && `(${col.dtype})`}
            </option>
          ))}
        </select>
        
        {sourceType === 'semantic_view' && columns.length > 0 && (
          <p className="text-xs text-gray-500 mt-1">
            Showing dimensions, facts, and metrics from semantic view
          </p>
        )}
      </div>
      
      {error && (
        <p className="text-sm text-red-500">{error}</p>
      )}
      
      {required && !value && hasSource && !loadingTables && !loadingColumns && (
        <p className="text-sm text-orange-600">Target column is required for this problem type</p>
      )}
    </div>
  );
}
