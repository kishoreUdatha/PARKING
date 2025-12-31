import mongoose from 'mongoose';

const reservationSchema = new mongoose.Schema({
  slotId: {
    type: String,
    required: true,
    index: true
  },
  plateNumber: {
    type: String,
    trim: true,
    uppercase: true,
    default: null
  },
  userPhone: {
    type: String,
    required: true
  },
  userEmail: {
    type: String,
    default: null
  },
  userName: {
    type: String,
    default: null
  },
  reservationTime: {
    type: Date,
    required: true,
    default: Date.now
  },
  expiryTime: {
    type: Date,
    required: true,
    index: true
  },
  status: {
    type: String,
    enum: ['active', 'fulfilled', 'expired', 'cancelled'],
    default: 'active',
    index: true
  },
  vehicleId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Vehicle',
    default: null
  },
  reservationFee: {
    type: Number,
    default: 0
  },
  paymentStatus: {
    type: String,
    enum: ['pending', 'paid', 'refunded'],
    default: 'pending'
  },
  paymentId: {
    type: String,
    default: null
  },
  cancellationReason: {
    type: String,
    default: null
  },
  reminderSent: {
    type: Boolean,
    default: false
  }
}, {
  timestamps: true
});

// Indexes
reservationSchema.index({ slotId: 1, status: 1 });
reservationSchema.index({ expiryTime: 1, status: 1 });
reservationSchema.index({ userPhone: 1 });

// Virtual for remaining time
reservationSchema.virtual('remainingTime').get(function() {
  if (this.status !== 'active') return 0;
  const now = new Date();
  const remaining = this.expiryTime - now;
  return Math.max(0, Math.ceil(remaining / (1000 * 60))); // minutes
});

// Method to check if reservation is expired
reservationSchema.methods.isExpired = function() {
  return new Date() > this.expiryTime;
};

// Method to fulfill reservation
reservationSchema.methods.fulfill = async function(vehicleId) {
  this.status = 'fulfilled';
  this.vehicleId = vehicleId;
  return await this.save();
};

// Method to cancel reservation
reservationSchema.methods.cancel = async function(reason = 'User cancelled') {
  this.status = 'cancelled';
  this.cancellationReason = reason;
  return await this.save();
};

// Method to expire reservation
reservationSchema.methods.expire = async function() {
  this.status = 'expired';
  return await this.save();
};

// Static method to get active reservations
reservationSchema.statics.getActiveReservations = function() {
  return this.find({
    status: 'active',
    expiryTime: { $gt: new Date() }
  }).sort({ reservationTime: -1 });
};

// Static method to get user's active reservations
reservationSchema.statics.getUserActiveReservations = function(userPhone) {
  return this.find({
    userPhone,
    status: 'active',
    expiryTime: { $gt: new Date() }
  }).sort({ reservationTime: -1 });
};

// Static method to clean expired reservations
reservationSchema.statics.cleanExpiredReservations = async function() {
  const now = new Date();
  const result = await this.updateMany(
    {
      status: 'active',
      expiryTime: { $lt: now }
    },
    {
      $set: { status: 'expired' }
    }
  );
  return result.modifiedCount;
};

// Pre-save middleware to set expiry time
reservationSchema.pre('save', function(next) {
  if (this.isNew && !this.expiryTime) {
    const holdMinutes = 10; // Default hold time
    this.expiryTime = new Date(this.reservationTime.getTime() + holdMinutes * 60000);
  }
  next();
});

const Reservation = mongoose.model('Reservation', reservationSchema);

export default Reservation;
