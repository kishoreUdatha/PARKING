import mongoose from 'mongoose';

const slotSchema = new mongoose.Schema({
  slotId: {
    type: String,
    required: true,
    unique: true,
    trim: true,
    uppercase: true,
    index: true
  },
  zone: {
    type: String,
    required: true,
    index: true
  },
  floor: {
    type: Number,
    required: true,
    default: 1
  },
  row: {
    type: Number,
    required: true
  },
  position: {
    type: Number,
    required: true
  },
  type: {
    type: String,
    enum: ['regular', 'disabled', 'ev_charging', 'vip'],
    default: 'regular',
    index: true
  },
  status: {
    type: String,
    enum: ['available', 'occupied', 'reserved', 'maintenance'],
    default: 'available',
    index: true
  },
  cameraId: {
    type: String,
    required: true
  },
  coordinates: {
    type: [[Number]], // Array of [x, y] pairs for polygon
    required: true
  },
  lastUpdated: {
    type: Date,
    default: Date.now
  },
  currentVehicle: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Vehicle',
    default: null
  },
  currentReservation: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Reservation',
    default: null
  },
  enabled: {
    type: Boolean,
    default: true
  },
  maintenanceNotes: {
    type: String,
    default: null
  },
  occupancyHistory: [{
    vehicleId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: 'Vehicle'
    },
    entryTime: Date,
    exitTime: Date,
    duration: Number
  }],
  confidenceScore: {
    type: Number, // CV model confidence (0-1)
    default: 1.0
  }
}, {
  timestamps: true
});

// Compound indexes
slotSchema.index({ zone: 1, floor: 1 });
slotSchema.index({ status: 1, type: 1 });
slotSchema.index({ slotId: 1, status: 1 });

// Virtual for full slot identifier
slotSchema.virtual('fullIdentifier').get(function() {
  return `${this.zone}-${this.slotId}`;
});

// Method to mark slot as occupied
slotSchema.methods.occupy = async function(vehicleId) {
  this.status = 'occupied';
  this.currentVehicle = vehicleId;
  this.currentReservation = null;
  this.lastUpdated = new Date();
  return await this.save();
};

// Method to mark slot as available
slotSchema.methods.free = async function() {
  this.status = 'available';
  this.currentVehicle = null;
  this.currentReservation = null;
  this.lastUpdated = new Date();
  return await this.save();
};

// Method to reserve slot
slotSchema.methods.reserve = async function(reservationId) {
  this.status = 'reserved';
  this.currentReservation = reservationId;
  this.lastUpdated = new Date();
  return await this.save();
};

// Static method to get available slots
slotSchema.statics.getAvailableSlots = function(filters = {}) {
  return this.find({
    status: 'available',
    enabled: true,
    ...filters
  }).sort({ zone: 1, row: 1, position: 1 });
};

// Static method to get slots by zone
slotSchema.statics.getByZone = function(zone) {
  return this.find({ zone, enabled: true })
    .sort({ row: 1, position: 1 });
};

// Static method to get slot statistics
slotSchema.statics.getStatistics = async function() {
  const stats = await this.aggregate([
    {
      $group: {
        _id: '$status',
        count: { $sum: 1 }
      }
    }
  ]);

  const typeStats = await this.aggregate([
    {
      $group: {
        _id: '$type',
        total: { $sum: 1 },
        available: {
          $sum: {
            $cond: [{ $eq: ['$status', 'available'] }, 1, 0]
          }
        },
        occupied: {
          $sum: {
            $cond: [{ $eq: ['$status', 'occupied'] }, 1, 0]
          }
        }
      }
    }
  ]);

  return {
    byStatus: stats,
    byType: typeStats
  };
};

// Add occupancy history entry
slotSchema.methods.addOccupancyHistory = async function(vehicleId, entryTime, exitTime, duration) {
  this.occupancyHistory.push({
    vehicleId,
    entryTime,
    exitTime,
    duration
  });

  // Keep only last 50 entries
  if (this.occupancyHistory.length > 50) {
    this.occupancyHistory = this.occupancyHistory.slice(-50);
  }

  return await this.save();
};

const Slot = mongoose.model('Slot', slotSchema);

export default Slot;
