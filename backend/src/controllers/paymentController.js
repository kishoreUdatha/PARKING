import asyncHandler from 'express-async-handler';
import Razorpay from 'razorpay';
import crypto from 'crypto';
import Transaction from '../models/Transaction.js';
import Vehicle from '../models/Vehicle.js';
import logger from '../utils/logger.js';

// Initialize Razorpay
let razorpayInstance = null;

if (process.env.RAZORPAY_KEY_ID && process.env.RAZORPAY_KEY_SECRET) {
  razorpayInstance = new Razorpay({
    key_id: process.env.RAZORPAY_KEY_ID,
    key_secret: process.env.RAZORPAY_KEY_SECRET
  });
  logger.info('Razorpay initialized successfully');
} else {
  logger.warn('Razorpay credentials not found - payment features will be limited');
}

// @desc    Create Razorpay order for payment
// @route   POST /api/payments/create-order
// @access  Public
export const createPaymentOrder = asyncHandler(async (req, res) => {
  const { transactionId, amount, currency = 'INR' } = req.body;

  if (!transactionId || !amount) {
    res.status(400);
    throw new Error('Transaction ID and amount are required');
  }

  if (!razorpayInstance) {
    res.status(503);
    throw new Error('Payment gateway not configured');
  }

  // Get transaction details
  const transaction = await Transaction.findById(transactionId);

  if (!transaction) {
    res.status(404);
    throw new Error('Transaction not found');
  }

  if (transaction.paymentStatus === 'success') {
    res.status(400);
    throw new Error('Transaction already paid');
  }

  // Create Razorpay order
  const options = {
    amount: Math.round(amount * 100), // Amount in paise
    currency,
    receipt: `receipt_${transaction._id}`,
    notes: {
      transactionId: transaction._id.toString(),
      plateNumber: transaction.plateNumber,
      slotId: transaction.slotId
    }
  };

  try {
    const order = await razorpayInstance.orders.create(options);

    // Update transaction with order ID
    transaction.orderId = order.id;
    transaction.paymentStatus = 'processing';
    await transaction.save();

    logger.info(`Razorpay order created: ${order.id} for transaction ${transactionId}`);

    res.status(200).json({
      success: true,
      data: {
        orderId: order.id,
        amount: order.amount,
        currency: order.currency,
        key: process.env.RAZORPAY_KEY_ID
      }
    });
  } catch (error) {
    logger.error(`Razorpay order creation failed: ${error.message}`);
    res.status(500);
    throw new Error('Failed to create payment order');
  }
});

// @desc    Verify Razorpay payment signature
// @route   POST /api/payments/verify
// @access  Public
export const verifyPayment = asyncHandler(async (req, res) => {
  const { razorpay_order_id, razorpay_payment_id, razorpay_signature, transactionId } = req.body;

  if (!razorpay_order_id || !razorpay_payment_id || !razorpay_signature) {
    res.status(400);
    throw new Error('Missing payment verification parameters');
  }

  if (!razorpayInstance) {
    res.status(503);
    throw new Error('Payment gateway not configured');
  }

  // Get transaction
  const transaction = await Transaction.findById(transactionId);

  if (!transaction) {
    res.status(404);
    throw new Error('Transaction not found');
  }

  // Verify signature
  const generatedSignature = crypto
    .createHmac('sha256', process.env.RAZORPAY_KEY_SECRET)
    .update(`${razorpay_order_id}|${razorpay_payment_id}`)
    .digest('hex');

  if (generatedSignature !== razorpay_signature) {
    logger.warn(`Payment verification failed for transaction ${transactionId}`);

    // Mark transaction as failed
    transaction.paymentStatus = 'failed';
    await transaction.save();

    res.status(400);
    throw new Error('Payment verification failed');
  }

  // Payment verified successfully
  transaction.paymentStatus = 'success';
  transaction.paymentId = razorpay_payment_id;
  transaction.razorpaySignature = razorpay_signature;
  transaction.paymentMethod = 'razorpay';

  if (!transaction.receiptNumber) {
    transaction.generateReceiptNumber();
  }

  await transaction.save();

  // Update vehicle payment status
  const vehicle = await Vehicle.findById(transaction.vehicleId);
  if (vehicle) {
    vehicle.paymentStatus = 'paid';
    vehicle.paymentMethod = 'razorpay';
    vehicle.paymentId = razorpay_payment_id;
    await vehicle.save();
  }

  logger.info(`Payment verified successfully: ${razorpay_payment_id} for transaction ${transactionId}`);

  res.status(200).json({
    success: true,
    message: 'Payment verified successfully',
    data: {
      transaction,
      receiptNumber: transaction.receiptNumber
    }
  });
});

// @desc    Mark payment as cash/manual
// @route   POST /api/payments/manual
// @access  Public/Admin
export const markManualPayment = asyncHandler(async (req, res) => {
  const { transactionId, paymentMethod = 'cash', notes } = req.body;

  if (!transactionId) {
    res.status(400);
    throw new Error('Transaction ID is required');
  }

  const transaction = await Transaction.findById(transactionId);

  if (!transaction) {
    res.status(404);
    throw new Error('Transaction not found');
  }

  if (transaction.paymentStatus === 'success') {
    res.status(400);
    throw new Error('Transaction already paid');
  }

  // Mark as paid
  transaction.paymentStatus = 'success';
  transaction.paymentMethod = paymentMethod;
  transaction.paymentId = `MANUAL_${Date.now()}`;

  if (notes) {
    transaction.notes = notes;
  }

  if (!transaction.receiptNumber) {
    transaction.generateReceiptNumber();
  }

  await transaction.save();

  // Update vehicle payment status
  const vehicle = await Vehicle.findById(transaction.vehicleId);
  if (vehicle) {
    vehicle.paymentStatus = 'paid';
    vehicle.paymentMethod = paymentMethod;
    await vehicle.save();
  }

  logger.info(`Manual payment recorded: ${paymentMethod} for transaction ${transactionId}`);

  res.status(200).json({
    success: true,
    message: 'Payment recorded successfully',
    data: transaction
  });
});

// @desc    Get transaction by ID
// @route   GET /api/payments/transaction/:id
// @access  Public
export const getTransaction = asyncHandler(async (req, res) => {
  const transaction = await Transaction.findById(req.params.id)
    .populate('vehicleId', 'plateNumber assignedSlot');

  if (!transaction) {
    res.status(404);
    throw new Error('Transaction not found');
  }

  res.status(200).json({
    success: true,
    data: transaction
  });
});

// @desc    Get all transactions with filters
// @route   GET /api/payments/transactions
// @access  Admin
export const getAllTransactions = asyncHandler(async (req, res) => {
  const { status, method, startDate, endDate, limit = 50, page = 1 } = req.query;

  const query = {};

  if (status) query.paymentStatus = status;
  if (method) query.paymentMethod = method;

  if (startDate || endDate) {
    query.createdAt = {};
    if (startDate) query.createdAt.$gte = new Date(startDate);
    if (endDate) query.createdAt.$lte = new Date(endDate);
  }

  const skip = (parseInt(page) - 1) * parseInt(limit);

  const [transactions, total] = await Promise.all([
    Transaction.find(query)
      .populate('vehicleId', 'plateNumber assignedSlot')
      .sort({ createdAt: -1 })
      .limit(parseInt(limit))
      .skip(skip),
    Transaction.countDocuments(query)
  ]);

  res.status(200).json({
    success: true,
    count: transactions.length,
    total,
    page: parseInt(page),
    pages: Math.ceil(total / parseInt(limit)),
    data: transactions
  });
});

// @desc    Get revenue statistics
// @route   GET /api/payments/revenue/stats
// @access  Admin
export const getRevenueStats = asyncHandler(async (req, res) => {
  const { startDate, endDate } = req.query;

  const start = startDate ? new Date(startDate) : null;
  const end = endDate ? new Date(endDate) : null;

  const stats = await Transaction.getRevenueStats(start, end);
  const dailyRevenue = await Transaction.getDailyRevenue();

  res.status(200).json({
    success: true,
    data: {
      overall: stats.overall,
      byMethod: stats.byMethod,
      today: dailyRevenue
    }
  });
});

// @desc    Initiate refund
// @route   POST /api/payments/refund
// @access  Admin
export const initiateRefund = asyncHandler(async (req, res) => {
  const { transactionId, amount, reason } = req.body;

  if (!transactionId || !amount) {
    res.status(400);
    throw new Error('Transaction ID and amount are required');
  }

  const transaction = await Transaction.findById(transactionId);

  if (!transaction) {
    res.status(404);
    throw new Error('Transaction not found');
  }

  if (transaction.paymentStatus !== 'success') {
    res.status(400);
    throw new Error('Only successful payments can be refunded');
  }

  if (amount > transaction.amount) {
    res.status(400);
    throw new Error('Refund amount cannot exceed transaction amount');
  }

  // For Razorpay payments
  if (transaction.paymentMethod === 'razorpay' && razorpayInstance) {
    try {
      const refund = await razorpayInstance.payments.refund(transaction.paymentId, {
        amount: Math.round(amount * 100), // Amount in paise
        notes: {
          reason: reason || 'Refund requested'
        }
      });

      transaction.paymentStatus = 'refunded';
      transaction.refundAmount = amount;
      transaction.refundReason = reason;
      transaction.refundDate = new Date();
      await transaction.save();

      logger.info(`Refund initiated: ${refund.id} for transaction ${transactionId}`);

      return res.status(200).json({
        success: true,
        message: 'Refund initiated successfully',
        data: {
          refundId: refund.id,
          amount,
          transaction
        }
      });
    } catch (error) {
      logger.error(`Refund failed: ${error.message}`);
      res.status(500);
      throw new Error('Refund processing failed');
    }
  }

  // For manual payments
  transaction.paymentStatus = 'refunded';
  transaction.refundAmount = amount;
  transaction.refundReason = reason;
  transaction.refundDate = new Date();
  await transaction.save();

  res.status(200).json({
    success: true,
    message: 'Refund recorded successfully',
    data: transaction
  });
});

export default {
  createPaymentOrder,
  verifyPayment,
  markManualPayment,
  getTransaction,
  getAllTransactions,
  getRevenueStats,
  initiateRefund
};
