import asyncHandler from 'express-async-handler';
import Vehicle from '../models/Vehicle.js';
import Slot from '../models/Slot.js';
import Reservation from '../models/Reservation.js';
import Transaction from '../models/Transaction.js';
import { calculateParkingFee } from '../utils/billing.js';
import { cacheHelpers } from '../config/redis.js';
import logger from '../utils/logger.js';

// @desc    Register vehicle entry
// @route   POST /api/parking/entry
// @access  Public
export const registerEntry = asyncHandler(async (req, res) => {
  const { plateNumber, assignedSlot, slotType, zone, floor, reservationId, entryImage } = req.body;

  // Validate required fields
  if (!plateNumber || !assignedSlot) {
    res.status(400);
    throw new Error('Plate number and assigned slot are required');
  }

  // Check if vehicle is already parked
  const existingVehicle = await Vehicle.findOne({
    plateNumber: plateNumber.toUpperCase(),
    status: 'parked'
  });

  if (existingVehicle) {
    res.status(400);
    throw new Error(`Vehicle ${plateNumber} is already parked at slot ${existingVehicle.assignedSlot}`);
  }

  // Check if slot is available
  const slot = await Slot.findOne({ slotId: assignedSlot });

  if (!slot) {
    res.status(404);
    throw new Error('Slot not found');
  }

  if (slot.status === 'occupied') {
    res.status(400);
    throw new Error('Slot is already occupied');
  }

  if (slot.status === 'maintenance') {
    res.status(400);
    throw new Error('Slot is under maintenance');
  }

  // Create vehicle entry
  const vehicle = await Vehicle.create({
    plateNumber: plateNumber.toUpperCase(),
    assignedSlot,
    slotType: slotType || slot.type,
    zone: zone || slot.zone,
    floor: floor || slot.floor,
    reservationId: reservationId || null,
    entryTime: new Date(),
    status: 'parked',
    entryImage
  });

  // Update slot status
  await slot.occupy(vehicle._id);

  // If reservation exists, fulfill it
  if (reservationId) {
    const reservation = await Reservation.findById(reservationId);
    if (reservation) {
      await reservation.fulfill(vehicle._id);
    }
  }

  // Clear slot cache
  await cacheHelpers.delete(`slot:${assignedSlot}`);
  await cacheHelpers.deletePattern('slots:*');

  logger.info(`Vehicle entry registered: ${plateNumber} at slot ${assignedSlot}`);

  res.status(201).json({
    success: true,
    message: 'Vehicle entry registered successfully',
    data: {
      vehicle,
      slot: {
        slotId: slot.slotId,
        zone: slot.zone,
        floor: slot.floor,
        type: slot.type
      },
      navigation: await getNavigationDirections(assignedSlot)
    }
  });
});

// @desc    Process vehicle exit
// @route   POST /api/parking/exit
// @access  Public
export const processExit = asyncHandler(async (req, res) => {
  const { plateNumber, exitImage, paymentMethod } = req.body;

  if (!plateNumber) {
    res.status(400);
    throw new Error('Plate number is required');
  }

  // Find the parked vehicle
  const vehicle = await Vehicle.findOne({
    plateNumber: plateNumber.toUpperCase(),
    status: 'parked'
  });

  if (!vehicle) {
    res.status(404);
    throw new Error(`No parked vehicle found with plate number ${plateNumber}`);
  }

  // Set exit time
  vehicle.exitTime = new Date();
  vehicle.exitImage = exitImage;

  // Calculate parking fee
  const billing = calculateParkingFee(
    vehicle.entryTime,
    vehicle.exitTime,
    vehicle.slotType
  );

  vehicle.duration = billing.duration;
  vehicle.amount = billing.totalAmount;
  vehicle.status = 'exited';

  // If amount is 0 (grace period), mark as paid
  if (billing.totalAmount === 0) {
    vehicle.paymentStatus = 'paid';
    vehicle.paymentMethod = 'free';
  } else if (paymentMethod) {
    vehicle.paymentMethod = paymentMethod;
  }

  await vehicle.save();

  // Create transaction record
  const transaction = await Transaction.create({
    vehicleId: vehicle._id,
    plateNumber: vehicle.plateNumber,
    transactionType: 'parking_fee',
    amount: billing.totalAmount,
    paymentMethod: vehicle.paymentMethod || 'pending',
    paymentStatus: billing.totalAmount === 0 ? 'success' : 'pending',
    entryTime: vehicle.entryTime,
    exitTime: vehicle.exitTime,
    duration: billing.duration,
    slotId: vehicle.assignedSlot,
    slotType: vehicle.slotType,
    baseAmount: billing.baseAmount,
    peakHourCharge: billing.peakHourCharge,
    slotTypeCharge: billing.slotTypeCharge,
    discount: billing.discount,
    discountReason: billing.discountReason,
    tax: billing.tax
  });

  // Free up the slot
  const slot = await Slot.findOne({ slotId: vehicle.assignedSlot });
  if (slot) {
    await slot.free();
    await slot.addOccupancyHistory(
      vehicle._id,
      vehicle.entryTime,
      vehicle.exitTime,
      billing.duration
    );
  }

  // Clear caches
  await cacheHelpers.delete(`slot:${vehicle.assignedSlot}`);
  await cacheHelpers.deletePattern('slots:*');
  await cacheHelpers.deletePattern('dashboard:*');

  logger.info(`Vehicle exit processed: ${plateNumber}, Amount: ₹${billing.totalAmount}`);

  res.status(200).json({
    success: true,
    message: 'Exit processed successfully',
    data: {
      vehicle,
      transaction,
      billing
    }
  });
});

// @desc    Get all slots with current status
// @route   GET /api/parking/slots
// @access  Public
export const getAllSlots = asyncHandler(async (req, res) => {
  const { zone, floor, type, status } = req.query;

  // Try to get from cache
  const cacheKey = `slots:${zone || 'all'}:${floor || 'all'}:${type || 'all'}:${status || 'all'}`;
  const cachedData = await cacheHelpers.get(cacheKey);

  if (cachedData) {
    return res.status(200).json({
      success: true,
      cached: true,
      data: cachedData
    });
  }

  // Build query
  const query = { enabled: true };
  if (zone) query.zone = zone;
  if (floor) query.floor = parseInt(floor);
  if (type) query.type = type;
  if (status) query.status = status;

  const slots = await Slot.find(query)
    .populate('currentVehicle', 'plateNumber entryTime')
    .sort({ zone: 1, row: 1, position: 1 });

  // Get statistics
  const stats = await Slot.getStatistics();

  const result = {
    slots,
    statistics: stats,
    totalSlots: slots.length
  };

  // Cache for 5 seconds
  await cacheHelpers.set(cacheKey, result, 5);

  res.status(200).json({
    success: true,
    cached: false,
    data: result
  });
});

// @desc    Get slot by ID
// @route   GET /api/parking/slots/:slotId
// @access  Public
export const getSlotById = asyncHandler(async (req, res) => {
  const { slotId } = req.params;

  // Try cache
  const cacheKey = `slot:${slotId}`;
  const cachedData = await cacheHelpers.get(cacheKey);

  if (cachedData) {
    return res.status(200).json({
      success: true,
      cached: true,
      data: cachedData
    });
  }

  const slot = await Slot.findOne({ slotId })
    .populate('currentVehicle', 'plateNumber entryTime amount')
    .populate('currentReservation', 'userPhone expiryTime');

  if (!slot) {
    res.status(404);
    throw new Error('Slot not found');
  }

  // Cache for 10 seconds
  await cacheHelpers.set(cacheKey, slot, 10);

  res.status(200).json({
    success: true,
    data: slot
  });
});

// @desc    Get currently parked vehicles
// @route   GET /api/parking/vehicles
// @access  Public
export const getCurrentlyParked = asyncHandler(async (req, res) => {
  const vehicles = await Vehicle.find({ status: 'parked' })
    .sort({ entryTime: -1 })
    .limit(100);

  res.status(200).json({
    success: true,
    count: vehicles.length,
    data: vehicles
  });
});

// @desc    Search vehicle by plate number
// @route   GET /api/parking/search/:plateNumber
// @access  Public
export const searchVehicle = asyncHandler(async (req, res) => {
  const { plateNumber } = req.params;

  const vehicles = await Vehicle.find({
    plateNumber: { $regex: plateNumber.toUpperCase(), $options: 'i' }
  })
    .sort({ entryTime: -1 })
    .limit(20);

  res.status(200).json({
    success: true,
    count: vehicles.length,
    data: vehicles
  });
});

// Helper function to get navigation directions
const getNavigationDirections = async (slotId) => {
  try {
    const fs = await import('fs/promises');
    const path = await import('path');
    const { fileURLToPath } = await import('url');

    const __filename = fileURLToPath(import.meta.url);
    const __dirname = path.dirname(__filename);

    const slotsConfigPath = path.join(__dirname, '../../../config/slots.json');
    const slotsConfig = JSON.parse(await fs.readFile(slotsConfigPath, 'utf8'));

    if (slotsConfig.navigation_graph && slotsConfig.navigation_graph[slotId]) {
      return slotsConfig.navigation_graph[slotId].directions;
    }

    return 'Follow the signs to your assigned slot';
  } catch (error) {
    logger.error(`Error getting navigation directions: ${error.message}`);
    return 'Follow the signs to your assigned slot';
  }
};

export default {
  registerEntry,
  processExit,
  getAllSlots,
  getSlotById,
  getCurrentlyParked,
  searchVehicle
};
