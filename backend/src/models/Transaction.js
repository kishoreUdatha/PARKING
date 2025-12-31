import mongoose from 'mongoose';

const transactionSchema = new mongoose.Schema({
  vehicleId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Vehicle',
    required: true,
    index: true
  },
  plateNumber: {
    type: String,
    required: true,
    uppercase: true
  },
  transactionType: {
    type: String,
    enum: ['parking_fee', 'reservation_fee', 'penalty', 'refund'],
    default: 'parking_fee',
    index: true
  },
  amount: {
    type: Number,
    required: true,
    min: 0
  },
  currency: {
    type: String,
    default: 'INR'
  },
  paymentMethod: {
    type: String,
    enum: ['cash', 'upi', 'card', 'wallet', 'razorpay'],
    required: true
  },
  paymentStatus: {
    type: String,
    enum: ['pending', 'processing', 'success', 'failed', 'refunded'],
    default: 'pending',
    index: true
  },
  paymentId: {
    type: String, // Razorpay payment ID
    default: null,
    index: true
  },
  orderId: {
    type: String, // Razorpay order ID
    default: null
  },
  razorpaySignature: {
    type: String,
    default: null
  },
  entryTime: {
    type: Date,
    required: true
  },
  exitTime: {
    type: Date,
    default: null
  },
  duration: {
    type: Number, // in minutes
    default: 0
  },
  slotId: {
    type: String,
    required: true
  },
  slotType: {
    type: String,
    enum: ['regular', 'disabled', 'ev_charging', 'vip'],
    default: 'regular'
  },
  baseAmount: {
    type: Number,
    default: 0
  },
  peakHourCharge: {
    type: Number,
    default: 0
  },
  slotTypeCharge: {
    type: Number,
    default: 0
  },
  discount: {
    type: Number,
    default: 0
  },
  discountReason: {
    type: String,
    default: null
  },
  tax: {
    type: Number,
    default: 0
  },
  receiptNumber: {
    type: String,
    unique: true,
    sparse: true
  },
  receiptGenerated: {
    type: Boolean,
    default: false
  },
  receiptPath: {
    type: String,
    default: null
  },
  receiptSentEmail: {
    type: Boolean,
    default: false
  },
  receiptSentWhatsApp: {
    type: Boolean,
    default: false
  },
  customerEmail: {
    type: String,
    default: null
  },
  customerPhone: {
    type: String,
    default: null
  },
  notes: {
    type: String,
    default: null
  },
  refundReason: {
    type: String,
    default: null
  },
  refundAmount: {
    type: Number,
    default: 0
  },
  refundDate: {
    type: Date,
    default: null
  }
}, {
  timestamps: true
});

// Indexes for performance
transactionSchema.index({ createdAt: -1 });
transactionSchema.index({ plateNumber: 1, createdAt: -1 });
transactionSchema.index({ paymentStatus: 1, createdAt: -1 });
transactionSchema.index({ transactionType: 1, paymentStatus: 1 });

// Virtual for formatted amount
transactionSchema.virtual('formattedAmount').get(function() {
  return `₹${this.amount.toFixed(2)}`;
});

// Method to generate unique receipt number
transactionSchema.methods.generateReceiptNumber = function() {
  const date = new Date();
  const year = date.getFullYear().toString().slice(-2);
  const month = (date.getMonth() + 1).toString().padStart(2, '0');
  const day = date.getDate().toString().padStart(2, '0');
  const random = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
  this.receiptNumber = `RCP${year}${month}${day}${random}`;
  return this.receiptNumber;
};

// Method to mark payment as successful
transactionSchema.methods.markPaid = async function(paymentId, paymentMethod = 'razorpay') {
  this.paymentStatus = 'success';
  this.paymentId = paymentId;
  this.paymentMethod = paymentMethod;
  if (!this.receiptNumber) {
    this.generateReceiptNumber();
  }
  return await this.save();
};

// Method to mark payment as failed
transactionSchema.methods.markFailed = async function(reason = null) {
  this.paymentStatus = 'failed';
  if (reason) {
    this.notes = reason;
  }
  return await this.save();
};

// Static method to get revenue statistics
transactionSchema.statics.getRevenueStats = async function(startDate, endDate) {
  const match = {
    paymentStatus: 'success',
    transactionType: { $in: ['parking_fee', 'reservation_fee'] }
  };

  if (startDate && endDate) {
    match.createdAt = { $gte: startDate, $lte: endDate };
  }

  const stats = await this.aggregate([
    { $match: match },
    {
      $group: {
        _id: null,
        totalRevenue: { $sum: '$amount' },
        totalTransactions: { $sum: 1 },
        averageTransaction: { $avg: '$amount' }
      }
    }
  ]);

  const byMethod = await this.aggregate([
    { $match: match },
    {
      $group: {
        _id: '$paymentMethod',
        count: { $sum: 1 },
        revenue: { $sum: '$amount' }
      }
    }
  ]);

  return {
    overall: stats[0] || { totalRevenue: 0, totalTransactions: 0, averageTransaction: 0 },
    byMethod
  };
};

// Static method to get daily revenue
transactionSchema.statics.getDailyRevenue = async function(date = new Date()) {
  const startOfDay = new Date(date);
  startOfDay.setHours(0, 0, 0, 0);

  const endOfDay = new Date(date);
  endOfDay.setHours(23, 59, 59, 999);

  const result = await this.aggregate([
    {
      $match: {
        paymentStatus: 'success',
        transactionType: { $in: ['parking_fee', 'reservation_fee'] },
        createdAt: { $gte: startOfDay, $lte: endOfDay }
      }
    },
    {
      $group: {
        _id: null,
        totalRevenue: { $sum: '$amount' },
        totalTransactions: { $sum: 1 }
      }
    }
  ]);

  return result[0] || { totalRevenue: 0, totalTransactions: 0 };
};

// Pre-save middleware
transactionSchema.pre('save', function(next) {
  if (this.isNew && !this.receiptNumber && this.paymentStatus === 'success') {
    this.generateReceiptNumber();
  }
  next();
});

const Transaction = mongoose.model('Transaction', transactionSchema);

export default Transaction;
