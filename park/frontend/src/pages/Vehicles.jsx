import { useState, useEffect } from 'react';
import { Car, Clock } from 'lucide-react';
import { vehiclesAPI } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

function Vehicles() {
  const [vehicles, setVehicles] = useState([]);
  const [filter, setFilter] = useState('active');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadVehicles();
  }, [filter]);

  const loadVehicles = async () => {
    try {
      setLoading(true);
      const response = await vehiclesAPI.getAll(filter);
      if (response.data.success) {
        setVehicles(response.data.vehicles);
      }
    } catch (error) {
      console.error('Error loading vehicles:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-800">Vehicles</h2>
          <p className="text-gray-600 mt-1">Manage parked vehicles</p>
        </div>
        <div className="flex space-x-2">
          {['active', 'exited', 'all'].map((status) => (
            <button
              key={status}
              onClick={() => setFilter(status)}
              className={`px-4 py-2 rounded-lg transition ${
                filter === status
                  ? 'bg-primary text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-100'
              }`}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="card text-center py-12">
          <p className="text-gray-600">Loading vehicles...</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {vehicles.map((vehicle) => (
            <div key={vehicle.id} className="card hover:shadow-lg transition">
              <div className="flex items-start justify-between">
                <div className="flex items-center space-x-3">
                  <div className="bg-primary p-3 rounded-lg">
                    <Car className="text-white" size={24} />
                  </div>
                  <div>
                    <h3 className="font-bold text-lg text-gray-800">
                      {vehicle.license_plate}
                    </h3>
                    <p className="text-sm text-gray-600">
                      Slot: {vehicle.slot_number || 'N/A'}
                    </p>
                  </div>
                </div>
                <span
                  className={`px-2 py-1 text-xs font-semibold rounded ${
                    vehicle.status === 'active'
                      ? 'bg-green-100 text-green-800'
                      : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  {vehicle.status}
                </span>
              </div>

              <div className="mt-4 space-y-2 text-sm">
                <div className="flex items-center text-gray-600">
                  <Clock size={16} className="mr-2" />
                  <span>
                    Entry: {formatDistanceToNow(new Date(vehicle.entry_time), { addSuffix: true })}
                  </span>
                </div>
                {vehicle.exit_time && (
                  <div className="flex items-center text-gray-600">
                    <Clock size={16} className="mr-2" />
                    <span>
                      Exit: {formatDistanceToNow(new Date(vehicle.exit_time), { addSuffix: true })}
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && vehicles.length === 0 && (
        <div className="card text-center py-12">
          <Car className="mx-auto text-gray-400 mb-4" size={48} />
          <p className="text-gray-600">No vehicles found</p>
        </div>
      )}
    </div>
  );
}

export default Vehicles;
