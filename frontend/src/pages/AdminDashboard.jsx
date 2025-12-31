import { useEffect, useState } from 'react';
import { dashboardAPI, parkingAPI } from '../services/api';
import socketService from '../services/socket';
import toast from 'react-hot-toast';

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [slots, setSlots] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
    setupSocketListeners();

    return () => {
      socketService.removeAllListeners('slot-update');
      socketService.removeAllListeners('vehicle-entry');
      socketService.removeAllListeners('vehicle-exit');
    };
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      const [statsRes, slotsRes, vehiclesRes] = await Promise.all([
        dashboardAPI.getStats(),
        parkingAPI.getAllSlots(),
        parkingAPI.getCurrentlyParked(),
      ]);

      setStats(statsRes.data.data);
      setSlots(slotsRes.data.data.slots || []);
      setVehicles(vehiclesRes.data.data || []);
    } catch (error) {
      console.error('Error loading dashboard:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const setupSocketListeners() {
    socketService.connect();
    socketService.joinAdminRoom();

    socketService.on('slot-update', (data) => {
      console.log('Slot update received:', data);
      loadDashboardData();
      toast.success('Parking status updated');
    });

    socketService.on('vehicle-entry', (data) => {
      console.log('Vehicle entry:', data);
      toast.success(`Vehicle entered: ${data.plateNumber}`);
      loadDashboardData();
    });

    socketService.on('vehicle-exit', (data) => {
      console.log('Vehicle exit:', data);
      toast.info(`Vehicle exited: ${data.plateNumber}`);
      loadDashboardData();
    });
  };

  const getSlotColor = (status) => {
    switch (status) {
      case 'available':
        return 'bg-green-500';
      case 'occupied':
        return 'bg-red-500';
      case 'reserved':
        return 'bg-yellow-500';
      case 'maintenance':
        return 'bg-gray-500';
      default:
        return 'bg-gray-300';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-xl">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
          <h1 className="text-3xl font-bold text-gray-900">Admin Dashboard</h1>
        </div>
      </header>

      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* Statistics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <StatCard
            title="Total Slots"
            value={stats?.totalSlots || 0}
            icon="🅿️"
            color="blue"
          />
          <StatCard
            title="Available"
            value={stats?.availableSlots || 0}
            icon="✅"
            color="green"
          />
          <StatCard
            title="Occupied"
            value={stats?.occupiedSlots || 0}
            icon="🚗"
            color="red"
          />
          <StatCard
            title="Occupancy Rate"
            value={`${stats?.occupancyRate || 0}%`}
            icon="📊"
            color="purple"
          />
        </div>

        {/* Parking Grid */}
        <div className="bg-white shadow rounded-lg p-6 mb-8">
          <h2 className="text-2xl font-bold mb-4">Parking Layout</h2>
          <div className="grid grid-cols-5 sm:grid-cols-10 gap-3">
            {slots.map((slot) => (
              <div
                key={slot.slotId}
                className={`${getSlotColor(slot.status)} rounded-lg p-4 text-white text-center cursor-pointer hover:opacity-80 transition`}
                title={`${slot.slotId} - ${slot.status}`}
              >
                <div className="font-bold text-sm">{slot.slotId}</div>
                {slot.currentVehicle && (
                  <div className="text-xs mt-1 truncate">
                    {slot.currentVehicle.plateNumber}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Legend */}
          <div className="mt-6 flex flex-wrap gap-4">
            <div className="flex items-center">
              <div className="w-4 h-4 bg-green-500 rounded mr-2"></div>
              <span className="text-sm">Available</span>
            </div>
            <div className="flex items-center">
              <div className="w-4 h-4 bg-red-500 rounded mr-2"></div>
              <span className="text-sm">Occupied</span>
            </div>
            <div className="flex items-center">
              <div className="w-4 h-4 bg-yellow-500 rounded mr-2"></div>
              <span className="text-sm">Reserved</span>
            </div>
            <div className="flex items-center">
              <div className="w-4 h-4 bg-gray-500 rounded mr-2"></div>
              <span className="text-sm">Maintenance</span>
            </div>
          </div>
        </div>

        {/* Currently Parked Vehicles */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-2xl font-bold mb-4">Currently Parked Vehicles</h2>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Plate Number
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Slot
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Entry Time
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {vehicles.map((vehicle) => (
                  <tr key={vehicle._id}>
                    <td className="px-6 py-4 whitespace-nowrap font-medium">
                      {vehicle.plateNumber}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {vehicle.assignedSlot}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {new Date(vehicle.entryTime).toLocaleString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {calculateDuration(vehicle.entryTime)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}

function StatCard({ title, value, icon, color }) {
  const colorClasses = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    red: 'bg-red-500',
    purple: 'bg-purple-500',
  };

  return (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className={`flex-shrink-0 ${colorClasses[color]} rounded-md p-3`}>
            <span className="text-2xl">{icon}</span>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="text-2xl font-semibold text-gray-900">{value}</dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}

function calculateDuration(entryTime) {
  const now = new Date();
  const entry = new Date(entryTime);
  const diffMs = now - entry;
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 60) {
    return `${diffMins} mins`;
  }

  const hours = Math.floor(diffMins / 60);
  const mins = diffMins % 60;
  return `${hours}h ${mins}m`;
}
