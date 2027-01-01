import { Link, useNavigate } from 'react-router-dom';
import { getToken, clearToken } from '../api/auth';
import { useEffect, useState } from 'react';

export default function Navigation() {
  const [authenticated, setAuthenticated] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const token = getToken();
    setAuthenticated(!!token);
  }, []);

  const handleLogout = () => {
    clearToken();
    setAuthenticated(false);
    navigate('/');
  };

  return (
    <nav className="bg-white shadow">
      <div className="container mx-auto px-6 py-4 flex justify-between items-center">
        <Link to="/" className="text-xl font-bold text-gray-800">KBOT</Link>
        <div className="space-x-4">
          {authenticated ? (
            <>
              <Link to="/dashboard" className="text-gray-600 hover:text-gray-900">Dashboard</Link>
              <Link to="/settings" className="text-gray-600 hover:text-gray-900">Settings</Link>
              <button
                onClick={handleLogout}
                className="text-gray-600 hover:text-gray-900"
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="text-gray-600 hover:text-gray-900">Log in</Link>
              <Link to="/signup" className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">Sign up</Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
