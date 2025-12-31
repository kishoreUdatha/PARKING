import { useEffect, useState } from 'react';
import { parkingAPI, reservationAPI } from '../services/api';
import socketService from '../services/socket';
import toast from 'react-hot-toast';

export default function UserDashboard() {
  const [slots, setSlots] = useState([]);
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [reservationModal, setReservationModal] = useState(false);
  const [userPhone, setUserPhone] = useState('');
  const [userName, setUserName] = useState('');
  const [plateNumber, setPlateNumber] = useState('');

  useEffect(() => {
    loadSlots();
    setupSocket();

    return () => {
      socketService.removeAllListeners('slot-update');
    };
  }, []);

  const loadSlots = async () => {
    try {
      const response = await parkingAPI.getAllSlots();
      setSlots(response.data.data.slots || []);
    } catch (error) {
      console.error('Error loading slots:', error);
      toast.error('Failed to load parking slots');
    }
  };

  const setupSocket = () => {
    socketService.connect();
    socketService.joinUserRoom();

    socketService.on('slot-update', () => {
      loadSlots();
    });
  };

  const handleReserveSlot = (slot) => {
    if (slot.status !== 'available') {
      toast.error('This slot is not available');
      return;
    }

    setSelectedSlot(slot);
    setReservationModal(true);
  };

  const submitReservation = async (e) => {
    e.preventDefault();

    if (!userPhone || !userName) {
      toast.error('Please fill in all required fields');
      return;
    }

    try {
      const response = await reservationAPI.create({
        slotId: selectedSlot.slotId,
        plateNumber: plateNumber || null,
        userPhone,
        userName,
      });

      toast.success(`Slot ${selectedSlot.slotId} reserved successfully!`);
      setReservationModal(false);
      resetForm();
      loadSlots();

      // Show navigation
      const directions = getNavigationDirections(selectedSlot.slotId);
      toast.success(directions, { duration: 8000 });
    } catch (error) {
      console.error('Error creating reservation:', error);
      toast.error(error.response?.data?.message || 'Failed to reserve slot');
    }
  };

  const resetForm = () => {
    setSelectedSlot(null);
    setUserPhone('');
    setUserName('');
    setPlateNumber('');
  };

  const getNavigationDirections = (slotId) => {
    // Simple navigation based on slot ID
    const zone = slotId.charAt(0);
    return `Navigate to Zone ${zone} → Find slot ${slotId}`;
  };

  const availableSlots = slots.filter((s) => s.status === 'available');

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-gradient-to-r from-blue-600 to-indigo-700 text-white shadow-lg">
        <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
          <h1 className="text-3xl font-bold">Find & Reserve Parking</h1>
          <p className="mt-2 text-blue-100">
            {availableSlots.length} slots available now
          </p>
        </div>
      </header>

      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* Available Slots Grid */}
        <div className="bg-white shadow rounded-lg p-6 mb-8">
          <h2 className="text-2xl font-bold mb-4">Available Parking Slots</h2>

          {availableSlots.length === 0 ? (
            <div className="text-center py-12 text-gray-500">
              <p className="text-xl">No slots available at the moment</p>
              <p className="mt-2">Please check back shortly</p>
            </div>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
              {availableSlots.map((slot) => (
                <button
                  key={slot.slotId}
                  onClick={() => handleReserveSlot(slot)}
                  className="bg-green-500 hover:bg-green-600 text-white rounded-lg p-6 transition transform hover:scale-105 shadow-md"
                >
                  <div className="text-2xl font-bold">{slot.slotId}</div>
                  <div className="text-sm mt-2">
                    {slot.type === 'disabled' && '♿ '}
                    {slot.type === 'ev_charging' && '⚡ '}
                    {slot.zone}
                  </div>
                  <div className="text-xs mt-1 opacity-90">Click to reserve</div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* All Slots Overview */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-2xl font-bold mb-4">Parking Map</h2>
          <div className="grid grid-cols-5 sm:grid-cols-10 gap-2">
            {slots.map((slot) => (
              <div
                key={slot.slotId}
                className={`rounded p-3 text-center text-sm ${
                  slot.status === 'available'
                    ? 'bg-green-100 text-green-800'
                    : slot.status === 'occupied'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-yellow-100 text-yellow-800'
                }`}
              >
                {slot.slotId}
              </div>
            ))}
          </div>
        </div>
      </main>

      {/* Reservation Modal */}
      {reservationModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-md w-full p-6">
            <h3 className="text-2xl font-bold mb-4">
              Reserve Slot {selectedSlot?.slotId}
            </h3>

            <form onSubmit={submitReservation}>
              <div className="mb-4">
                <label className="block text-sm font-medium mb-2">Your Name *</label>
                <input
                  type="text"
                  value={userName}
                  onChange={(e) => setUserName(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  required
                />
              </div>

              <div className="mb-4">
                <label className="block text-sm font-medium mb-2">Phone Number *</label>
                <input
                  type="tel"
                  value={userPhone}
                  onChange={(e) => setUserPhone(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="1234567890"
                  required
                />
              </div>

              <div className="mb-6">
                <label className="block text-sm font-medium mb-2">
                  Vehicle Plate Number (Optional)
                </label>
                <input
                  type="text"
                  value={plateNumber}
                  onChange={(e) => setPlateNumber(e.target.value.toUpperCase())}
                  className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="AB12CD3456"
                />
              </div>

              <div className="bg-blue-50 p-4 rounded-lg mb-6">
                <p className="text-sm text-blue-800">
                  Reservation valid for 10 minutes. ₹10 reservation fee.
                </p>
              </div>

              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => {
                    setReservationModal(false);
                    resetForm();
                  }}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                >
                  Confirm Reservation
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
