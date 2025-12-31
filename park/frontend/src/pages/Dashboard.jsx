import { useState, useEffect } from 'react';
import { Car, Square, Users, IndianRupee } from 'lucide-react';
import socketService from '../services/socket';
import { adminAPI, slotsAPI } from '../services/api';
import ParkingGrid from '../components/ParkingGrid';
import StatsCard from '../components/StatsCard';

function Dashboard() {
  const [stats, setStats] = useState({
    total_slots: 0,
    occupied_slots: 0,
    available_slots: 0,
    active_vehicles: 0,
    today_revenue: 0,
    occupancy_rate: 0
  });

  const [slots, setSlots] = useState([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    // Connect to socket
    socketService.connect();

    // Load initial data
    loadDashboardData();

    // Socket event listeners
    socketService.on('connection_response', (data) => {
      console.log('Connected:', data);
      setConnected(true);
    });

    socketService.on('slot_status_update', (data) => {
      console.log('Slot status update:', data);
      if (data.slots) {
        setSlots(data.slots);
      }
      if (data.summary) {
        updateStatsFromSummary(data.summary);
      }
    });

    socketService.on('vehicle_entry', (data) => {
      console.log('Vehicle entry:', data);
      loadDashboardData();
    });

    socketService.on('vehicle_exit', (data) => {
      console.log('Vehicle exit:', data);
      loadDashboardData();
    });

    // Request initial slot status
    socketService.requestSlotStatus();

    // Cleanup on unmount
    return () => {
      socketService.disconnect();
    };
  }, []);

  const loadDashboardData = async () => {
    try {
      const [dashboardRes, slotsRes] = await Promise.all([
        adminAPI.getDashboard(),
        slotsAPI.getAll()
      ]);

      if (dashboardRes.data.success) {
        const data = dashboardRes.data;
        setStats({
          total_slots: data.slots.total,
          occupied_slots: data.slots.occupied,
          available_slots: data.slots.available,
          active_vehicles: data.vehicles.active,
          today_revenue: data.revenue.today,
          occupancy_rate: data.slots.occupancy_rate
        });
      }

      if (slotsRes.data.success) {
        setSlots(slotsRes.data.slots);
      }
    } catch (error) {
      console.error('Error loading dashboard data:', error);
    }
  };

  const updateStatsFromSummary = (summary) => {
    setStats(prev => ({
      ...prev,
      total_slots: summary.total,
      occupied_slots: summary.occupied,
      available_slots: summary.available,
      occupancy_rate: summary.occupancy_rate
    }));
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-800">Dashboard</h2>
          <p className="text-gray-600 mt-1">Real-time parking lot overview</p>
        </div>
        <div className="flex items-center space-x-2">
          <div className={`w-3 h-3 rounded-full ${connected ? 'bg-green-500' : 'bg-red-500'} animate-pulse`}></div>
          <span className="text-sm text-gray-600">
            {connected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatsCard
          title="Total Slots"
          value={stats.total_slots}
          icon={<Square className="text-blue-500" size={24} />}
          color="blue"
        />
        <StatsCard
          title="Available"
          value={stats.available_slots}
          icon={<Square className="text-green-500" size={24} />}
          color="green"
        />
        <StatsCard
          title="Occupied"
          value={stats.occupied_slots}
          icon={<Car className="text-red-500" size={24} />}
          color="red"
          subtitle={`${stats.occupancy_rate}% occupancy`}
        />
        <StatsCard
          title="Today's Revenue"
          value={`₹${stats.today_revenue.toFixed(2)}`}
          icon={<IndianRupee className="text-purple-500" size={24} />}
          color="purple"
        />
      </div>

      {/* Parking Grid */}
      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-xl font-semibold text-gray-800">Parking Layout</h3>
          <div className="flex items-center space-x-4 text-sm">
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-green-500 rounded"></div>
              <span>Available</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-red-500 rounded"></div>
              <span>Occupied</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-yellow-500 rounded"></div>
              <span>Reserved</span>
            </div>
          </div>
        </div>
        <ParkingGrid slots={slots} />
      </div>

      {/* Recent Activity */}
      <div className="card">
        <h3 className="text-xl font-semibold text-gray-800 mb-4">Recent Activity</h3>
        <div className="text-gray-600">
          <p>Real-time activity will appear here...</p>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
