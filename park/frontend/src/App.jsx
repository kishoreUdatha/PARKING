import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { Car } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import Vehicles from './pages/Vehicles';
import Reservations from './pages/Reservations';
import Billing from './pages/Billing';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <header className="bg-primary text-white shadow-lg">
          <div className="container mx-auto px-4 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <Car size={32} />
                <h1 className="text-2xl font-bold">Smart Parking System</h1>
              </div>
              <nav className="flex space-x-6">
                <Link to="/" className="hover:text-gray-300 transition">
                  Dashboard
                </Link>
                <Link to="/vehicles" className="hover:text-gray-300 transition">
                  Vehicles
                </Link>
                <Link to="/reservations" className="hover:text-gray-300 transition">
                  Reservations
                </Link>
                <Link to="/billing" className="hover:text-gray-300 transition">
                  Billing
                </Link>
              </nav>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="container mx-auto px-4 py-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/vehicles" element={<Vehicles />} />
            <Route path="/reservations" element={<Reservations />} />
            <Route path="/billing" element={<Billing />} />
          </Routes>
        </main>

        {/* Footer */}
        <footer className="bg-gray-800 text-white py-6 mt-12">
          <div className="container mx-auto px-4 text-center">
            <p>&copy; 2024 Smart Parking Management System. All rights reserved.</p>
          </div>
        </footer>
      </div>
    </Router>
  );
}

export default App;
