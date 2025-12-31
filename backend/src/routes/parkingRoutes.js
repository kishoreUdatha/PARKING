import express from 'express';
import {
  registerEntry,
  processExit,
  getAllSlots,
  getSlotById,
  getCurrentlyParked,
  searchVehicle
} from '../controllers/parkingController.js';

const router = express.Router();

// Entry and exit routes
router.post('/entry', registerEntry);
router.post('/exit', processExit);

// Slot routes
router.get('/slots', getAllSlots);
router.get('/slots/:slotId', getSlotById);

// Vehicle routes
router.get('/vehicles', getCurrentlyParked);
router.get('/search/:plateNumber', searchVehicle);

export default router;
