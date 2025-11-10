// frontend/src/contexts/DataModeContext.jsx
import React, { createContext, useContext, useState, useEffect } from 'react';
import { setDataMode as setDataServiceMode } from '../services/dataService';

const DataModeContext = createContext();

const DATA_MODE_KEY = 'bitcoin-forecast-data-mode';
const DEFAULT_MODE = 'live'; // 'live' or 'preloaded'

export function DataModeProvider({ children }) {
  const [dataMode, setDataModeState] = useState(() => {
    // Load from localStorage on initialization
    const saved = localStorage.getItem(DATA_MODE_KEY);
    return saved === 'preloaded' ? 'preloaded' : DEFAULT_MODE;
  });

  // Sync with dataService when mode changes
  useEffect(() => {
    // Save to localStorage whenever mode changes
    localStorage.setItem(DATA_MODE_KEY, dataMode);
    // Sync with dataService
    setDataServiceMode(dataMode);
  }, [dataMode]);

  const toggleDataMode = () => {
    setDataModeState(prev => prev === 'live' ? 'preloaded' : 'live');
  };

  const setMode = (mode) => {
    if (mode === 'live' || mode === 'preloaded') {
      setDataModeState(mode);
    }
  };

  const value = {
    dataMode,
    isPreloadedMode: dataMode === 'preloaded',
    isLiveMode: dataMode === 'live',
    toggleDataMode,
    setMode,
  };

  return (
    <DataModeContext.Provider value={value}>
      {children}
    </DataModeContext.Provider>
  );
}

export function useDataMode() {
  const context = useContext(DataModeContext);
  if (!context) {
    throw new Error('useDataMode must be used within a DataModeProvider');
  }
  return context;
}

