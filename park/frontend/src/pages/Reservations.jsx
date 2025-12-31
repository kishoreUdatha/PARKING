import { useState, useEffect } from 'react';
import { Calendar, Clock, X } from 'lucide-react';
import { reservationsAPI, slotsAPI } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

function Reservations() {
  const [reservations, setReservations] = useState([]);
  const [availableSlots, setAvailableSlots] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [loading, setLoading] = useState(true);
  const [formData, setFormData] = useState({
    license_plate: '',
    user_phone: '',
    user_email: '',
    slot_type: 'regular'
  });

  useEffect(() => {
    loadReservations();
    loadAvailableSlots();
  }, []);

  const loadReservations = async () => {
    try {
      setLoading(true);
      const response = await reservationsAPI.getAll({ status: 'active' });
      if (response.data.success) {
        setReservations(response.data.reservations);
      }
    } catch (error) {
      console.error('Error loading reservations:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadAvailableSlots = async () => {
    try {
      const response = await slotsAPI.getAvailable();
      if (response.data.success) {
        setAvailableSlots(response.data.slots);
      }
    } catch (error) {
      console.error('Error loading available slots:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await reservationsAPI.create(formData);
      if (response.data.success) {
        alert('Reservation created successfully!');
        setShowModal(false);
        setFormData({
          license_plate: '',
          user_phone: '',
          user_email: '',
          slot_type: 'regular'
        });
        loadReservations();
        loadAvailableSlots();
      }
    } catch (error) {
      alert('Error creating reservation: ' + (error.response?.data?.error || error.message));
    }
  };

  const handleCancel = async (id) => {
    if (!confirm('Are you sure you want to cancel this reservation?')) return;

    try {
      const response = await reservationsAPI.cancel(id);
      if (response.data.success) {
        alert('Reservation cancelled');
        loadReservations();
        loadAvailableSlots();
      }
    } catch (error) {
      alert('Error cancelling reservation: ' + error.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-800">Reservations</h2>
          <p className="text-gray-600 mt-1">Manage parking slot reservations</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="btn-primary"
          disabled={availableSlots.length === 0}
        >
          New Reservation
        </button>
      </div>

      {/* Available Slots Info */}
      <div className="card bg-blue-50 border border-blue-200">
        <p className="text-blue-800">
          <strong>{availableSlots.length}</strong> slots available for reservation
        </p>
      </div>

      {/* Reservations List */}
      {loading ? (
        <div className="card text-center py-12">
          <p className="text-gray-600">Loading reservations...</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {reservations.map((reservation) => (
            <div key={reservation.id} className="card hover:shadow-lg transition">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="font-bold text-lg text-gray-800">
                    Slot {reservation.slot_number}
                  </h3>
                  <p className="text-sm text-gray-600">
                    {reservation.user_phone || 'No phone'}
                  </p>
                </div>
                <button
                  onClick={() => handleCancel(reservation.id)}
                  className="text-red-500 hover:text-red-700"
                >
                  <X size={20} />
                </button>
              </div>

              <div className="space-y-2 text-sm">
                <div className="flex items-center text-gray-600">
                  <Calendar size={16} className="mr-2" />
                  <span>
                    Reserved: {formatDistanceToNow(new Date(reservation.reservation_time), { addSuffix: true })}
                  </span>
                </div>
                <div className="flex items-center text-gray-600">
                  <Clock size={16} className="mr-2" />
                  <span>
                    Expires: {formatDistanceToNow(new Date(reservation.expiry_time), { addSuffix: true })}
                  </span>
                </div>
              </div>

              {reservation.time_remaining > 0 && (
                <div className="mt-4 bg-yellow-50 border border-yellow-200 rounded p-2 text-center">
                  <span className="text-sm text-yellow-800 font-semibold">
                    {Math.floor(reservation.time_remaining / 60)}:{String(reservation.time_remaining % 60).padStart(2, '0')} remaining
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {!loading && reservations.length === 0 && (
        <div className="card text-center py-12">
          <Calendar className="mx-auto text-gray-400 mb-4" size={48} />
          <p className="text-gray-600">No active reservations</p>
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-8 max-w-md w-full mx-4">
            <h3 className="text-2xl font-bold text-gray-800 mb-4">New Reservation</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  License Plate *
                </label>
                <input
                  type="text"
                  required
                  value={formData.license_plate}
                  onChange={(e) => setFormData({ ...formData, license_plate: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
                  placeholder="Enter license plate"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Phone Number
                </label>
                <input
                  type="tel"
                  value={formData.user_phone}
                  onChange={(e) => setFormData({ ...formData, user_phone: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
                  placeholder="Enter phone number"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Email
                </label>
                <input
                  type="email"
                  value={formData.user_email}
                  onChange={(e) => setFormData({ ...formData, user_email: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
                  placeholder="Enter email"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Slot Type
                </label>
                <select
                  value={formData.slot_type}
                  onChange={(e) => setFormData({ ...formData, slot_type: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
                >
                  <option value="regular">Regular</option>
                  <option value="handicap">Handicap</option>
                  <option value="electric">Electric</option>
                </select>
              </div>

              <div className="flex space-x-4 pt-4">
                <button type="submit" className="btn-primary flex-1">
                  Reserve (10 min hold)
                </button>
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Reservations;
