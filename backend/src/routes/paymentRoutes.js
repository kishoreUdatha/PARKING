import express from 'express';
import {
  createPaymentOrder,
  verifyPayment,
  markManualPayment,
  getTransaction,
  getAllTransactions,
  getRevenueStats,
  initiateRefund
} from '../controllers/paymentController.js';

const router = express.Router();

router.post('/create-order', createPaymentOrder);
router.post('/verify', verifyPayment);
router.post('/manual', markManualPayment);
router.get('/transaction/:id', getTransaction);
router.get('/transactions', getAllTransactions);
router.get('/revenue/stats', getRevenueStats);
router.post('/refund', initiateRefund);

export default router;
