import express from 'express';
import {
  createReservation,
  getActiveReservations,
  getUserReservations,
  getReservationById,
  cancelReservation,
  cleanExpiredReservations
} from '../controllers/reservationController.js';

const router = express.Router();

router.post('/', createReservation);
router.get('/active', getActiveReservations);
router.get('/user/:phone', getUserReservations);
router.get('/:id', getReservationById);
router.put('/:id/cancel', cancelReservation);
router.post('/cleanup', cleanExpiredReservations);

export default router;
