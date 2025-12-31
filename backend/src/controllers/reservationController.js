import asyncHandler from 'express-async-handler';
import Reservation from '../models/Reservation.js';
import Slot from '../models/Slot.js';
import { cacheHelpers } from '../config/redis.js';
import logger from '../utils/logger.js';
import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Load pricing config
let pricingConfig = null;
const loadPricingConfig = async () => {
  if (!pricingConfig) {
    try {
      const configPath = path.join(__dirname, '../../../config/pricing.json');
      const configData = await fs.readFile(configPath, 'utf8');
      pricingConfig = JSON.parse(configData);
    } catch (error) {
      pricingConfig = { reservation_fee: 10, reservation_hold_minutes: 10 };
    }
  }
  return pricingConfig;
};

// @desc    Create a new reservation
// @route   POST /api/reservations
// @access  Public
export const createReservation = asyncHandler(async (req, res) => {
  const { slotId, plateNumber, userPhone, userEmail, userName } = req.body;

  // Validate required fields
  if (!slotId || !userPhone) {
    res.status(400);
    throw new Error('Slot ID and user phone are required');
  }

  // Check if slot exists and is available
  const slot = await Slot.findOne({ slotId });

  if (!slot) {
    res.status(404);
    throw new Error('Slot not found');
  }

  if (slot.status !== 'available') {
    res.status(400);
    throw new Error(`Slot is ${slot.status} and cannot be reserved`);
  }

  // Check if user already has an active reservation
  const existingReservation = await Reservation.findOne({
    userPhone,
    status: 'active',
    expiryTime: { $gt: new Date() }
  });

  if (existingReservation) {
    res.status(400);
    throw new Error(`You already have an active reservation for slot ${existingReservation.slotId}`);
  }

  // Load pricing config
  const config = await loadPricingConfig();

  // Calculate expiry time
  const reservationTime = new Date();
  const holdMinutes = config.reservation_hold_minutes || 10;
  const expiryTime = new Date(reservationTime.getTime() + holdMinutes * 60000);

  // Create reservation
  const reservation = await Reservation.create({
    slotId,
    plateNumber: plateNumber ? plateNumber.toUpperCase() : null,
    userPhone,
    userEmail,
    userName,
    reservationTime,
    expiryTime,
    reservationFee: config.reservation_fee || 10,
    status: 'active',
    paymentStatus: 'pending'
  });

  // Update slot status
  await slot.reserve(reservation._id);

  // Clear cache
  await cacheHelpers.delete(`slot:${slotId}`);
  await cacheHelpers.deletePattern('slots:*');

  logger.info(`Reservation created: ${reservation._id} for slot ${slotId}`);

  res.status(201).json({
    success: true,
    message: 'Reservation created successfully',
    data: {
      reservation,
      expiryMinutes: holdMinutes,
      expiryTime: expiryTime.toISOString()
    }
  });
});

// @desc    Get all active reservations
// @route   GET /api/reservations/active
// @access  Public
export const getActiveReservations = asyncHandler(async (req, res) => {
  const reservations = await Reservation.getActiveReservations();

  res.status(200).json({
    success: true,
    count: reservations.length,
    data: reservations
  });
});

// @desc    Get user's reservations
// @route   GET /api/reservations/user/:phone
// @access  Public
export const getUserReservations = asyncHandler(async (req, res) => {
  const { phone } = req.params;
  const { status } = req.query;

  const query = { userPhone: phone };
  if (status) {
    query.status = status;
  }

  const reservations = await Reservation.find(query)
    .sort({ reservationTime: -1 })
    .limit(20);

  res.status(200).json({
    success: true,
    count: reservations.length,
    data: reservations
  });
});

// @desc    Get reservation by ID
// @route   GET /api/reservations/:id
// @access  Public
export const getReservationById = asyncHandler(async (req, res) => {
  const reservation = await Reservation.findById(req.params.id);

  if (!reservation) {
    res.status(404);
    throw new Error('Reservation not found');
  }

  res.status(200).json({
    success: true,
    data: reservation
  });
});

// @desc    Cancel a reservation
// @route   PUT /api/reservations/:id/cancel
// @access  Public
export const cancelReservation = asyncHandler(async (req, res) => {
  const { reason } = req.body;
  const reservation = await Reservation.findById(req.params.id);

  if (!reservation) {
    res.status(404);
    throw new Error('Reservation not found');
  }

  if (reservation.status !== 'active') {
    res.status(400);
    throw new Error('Only active reservations can be cancelled');
  }

  // Cancel the reservation
  await reservation.cancel(reason || 'User cancelled');

  // Free up the slot
  const slot = await Slot.findOne({ slotId: reservation.slotId });
  if (slot && slot.status === 'reserved') {
    await slot.free();
  }

  // Clear cache
  await cacheHelpers.delete(`slot:${reservation.slotId}`);
  await cacheHelpers.deletePattern('slots:*');

  logger.info(`Reservation cancelled: ${reservation._id}`);

  res.status(200).json({
    success: true,
    message: 'Reservation cancelled successfully',
    data: reservation
  });
});

// @desc    Clean expired reservations (cron job endpoint)
// @route   POST /api/reservations/cleanup
// @access  Private/Admin
export const cleanExpiredReservations = asyncHandler(async (req, res) => {
  // Find all expired reservations
  const expiredReservations = await Reservation.find({
    status: 'active',
    expiryTime: { $lt: new Date() }
  });

  // Update reservation status
  const count = await Reservation.cleanExpiredReservations();

  // Free up the slots
  for (const reservation of expiredReservations) {
    const slot = await Slot.findOne({ slotId: reservation.slotId });
    if (slot && slot.status === 'reserved') {
      await slot.free();
      await cacheHelpers.delete(`slot:${reservation.slotId}`);
    }
  }

  // Clear cache
  await cacheHelpers.deletePattern('slots:*');

  logger.info(`Cleaned ${count} expired reservations`);

  res.status(200).json({
    success: true,
    message: `Cleaned ${count} expired reservations`,
    count
  });
});

export default {
  createReservation,
  getActiveReservations,
  getUserReservations,
  getReservationById,
  cancelReservation,
  cleanExpiredReservations
};
