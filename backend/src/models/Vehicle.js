import mongoose from 'mongoose';

const vehicleSchema = new mongoose.Schema({
  plateNumber: {
    type: String,
    required: true,
    trim: true,
    uppercase: true,
    index: true
  },
  entryTime: {
    type: Date,
    required: true,
    default: Date.now
  },
  exitTime: {
    type: Date,
    default: null
  },
  assignedSlot: {
    type: String,
    required: true,
    index: true
  },
  slotType: {
    type: String,
    enum: ['regular', 'disabled', 'ev_charging', 'vip'],
    default: 'regular'
  },
  zone: {
    type: String,
    required: true
  },
  floor: {
    type: Number,
    default: 1
  },
  status: {
    type: String,
    enum: ['parked', 'exited'],
    default: 'parked',
    index: true
  },
  duration: {
    type: Number, // in minutes
    default: 0
  },
  amount: {
    type: Number,
    default: 0
  },
  paymentStatus: {
    type: String,
    enum: ['pending', 'paid', 'failed', 'refunded'],
    default: 'pending',
    index: true
  },
  paymentMethod: {
    type: String,
    enum: ['cash', 'upi', 'card', 'wallet', 'razorpay'],
    default: null
  },
  paymentId: {
    type: String,
    default: null
  },
  reservationId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Reservation',
    default: null
  },
  entryImage: {
    type: String, // Path to captured plate image
    default: null
  },
  exitImage: {
    type: String,
    default: null
  },
  vehicleType: {
    type: String,
    enum: ['car', 'motorcycle', 'truck', 'van', 'other'],
    default: 'car'
  },
  ownerPhone: {
    type: String,
    default: null
  },
  ownerEmail: {
    type: String,
    default: null
  },
  receiptGenerated: {
    type: Boolean,
    default: false
  },
  receiptPath: {
    type: String,
    default: null
  },
  notes: {
    type: String,
    default: null
  }
}, {
  timestamps: true
});

// Indexes for performance
vehicleSchema.index({ plateNumber: 1, status: 1 });
vehicleSchema.index({ entryTime: -1 });
vehicleSchema.index({ assignedSlot: 1, status: 1 });

// Virtual for formatted entry time
vehicleSchema.virtual('formattedEntryTime').get(function() {
  return this.entryTime.toLocaleString();
});

// Virtual for formatted exit time
vehicleSchema.virtual('formattedExitTime').get(function() {
  return this.exitTime ? this.exitTime.toLocaleString() : null;
});

// Method to calculate parking duration
vehicleSchema.methods.calculateDuration = function() {
  if (this.exitTime) {
    const durationMs = this.exitTime - this.entryTime;
    return Math.ceil(durationMs / (1000 * 60)); // Convert to minutes
  }
  const currentTime = new Date();
  const durationMs = currentTime - this.entryTime;
  return Math.ceil(durationMs / (1000 * 60));
};

// Static method to get currently parked vehicles
vehicleSchema.statics.getCurrentlyParked = function() {
  return this.find({ status: 'parked' }).sort({ entryTime: -1 });
};

// Static method to get vehicles by slot
vehicleSchema.statics.getBySlot = function(slotId) {
  return this.findOne({ assignedSlot: slotId, status: 'parked' });
};

// Pre-save middleware to calculate duration before saving
vehicleSchema.pre('save', function(next) {
  if (this.isModified('exitTime') && this.exitTime) {
    this.duration = this.calculateDuration();
  }
  next();
});

const Vehicle = mongoose.model('Vehicle', vehicleSchema);

export default Vehicle;
