import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';
import Login from './pages/Login';
import Register from './components/Register';
import Dashboard from './components/Dashboard';
import Navbar from './components/Navbar';
import ErrorBoundary from './components/ErrorBoundary';

const App: React.FC = () => {
  const { isAuthenticated, checkAuth } = useAuthStore();
  const [isInitializing, setIsInitializing] = useState(true);

  useEffect(() => {
    const initialize = async () => {
      await checkAuth();
      setIsInitializing(false);
    };
    initialize();
  }, [checkAuth]);

  // Show a blank screen while initializing to prevent routing glitches
  if (isInitializing) {
    return <div className="min-h-screen bg-background" />;
  }

  return (
    <Router>
      <div className="min-h-screen bg-background">
        {/* Show navbar only for authenticated routes */}
        {isAuthenticated && <Navbar />}
        
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={
            isAuthenticated ? <Navigate to="/dashboard" /> : <Login />
          } />
          <Route path="/register" element={
            isAuthenticated ? <Navigate to="/dashboard" /> : <Register />
          } />
          
          {/* Protected routes */}
          <Route path="/dashboard" element={
            isAuthenticated ? (
              <ErrorBoundary>
                <Dashboard />
              </ErrorBoundary>
            ) : (
              <Navigate to="/login" />
            )
          } />
          <Route path="/history" element={<Navigate to="/dashboard#history-sidebar" replace />} />
          
          {/* Default route */}
          <Route path="/" element={
            isAuthenticated ? <Navigate to="/dashboard" /> : <Navigate to="/login" />
          } />
          
          {/* Catch all */}
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </div>
    </Router>
  );
};

export default App;