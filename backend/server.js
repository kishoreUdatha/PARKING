import express from 'express';
import { createServer } from 'http';
import { Server } from 'socket.io';
import dotenv from 'dotenv';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import rateLimit from 'express-rate-limit';
import path from 'path';
import { fileURLToPath } from 'url';

// Import configurations
import connectDB from './src/config/database.js';
import redis, { redisSub, cacheHelpers } from './src/config/redis.js';
import logger from './src/utils/logger.js';

// Import routes
import parkingRoutes from './src/routes/parkingRoutes.js';
import reservationRoutes from './src/routes/reservationRoutes.js';
import paymentRoutes from './src/routes/paymentRoutes.js';

// Import models
import Slot from './src/models/Slot.js';
import Vehicle from './src/models/Vehicle.js';
import Reservation from './src/models/Reservation.js';

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const httpServer = createServer(app);

// Socket.io setup with CORS
const io = new Server(httpServer, {
  cors: {
    origin: process.env.FRONTEND_URL || 'http://localhost:3000',
    methods: ['GET', 'POST'],
    credentials: true
  },
  transports: ['websocket', 'polling']
});

// Middleware
app.use(helmet());
app.use(cors({
  origin: process.env.FRONTEND_URL || 'http://localhost:3000',
  credentials: true
}));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(morgan('combined', {
  stream: { write: (message) => logger.info(message.trim()) }
}));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // Limit each IP to 100 requests per windowMs
  message: 'Too many requests from this IP, please try again later.'
});

app.use('/api/', limiter);

// Health check endpoint
app.get('/health', (req, res) => {
  res.status(200).json({
    success: true,
    message: 'Server is healthy',
    timestamp: new Date().toISOString(),
    uptime: process.uptime()
  });
});

// API Routes
app.use('/api/parking', parkingRoutes);
app.use('/api/reservations', reservationRoutes);
app.use('/api/payments', paymentRoutes);

// Dashboard statistics endpoint
app.get('/api/dashboard/stats', async (req, res) => {
  try {
    // Try cache first
    const cacheKey = 'dashboard:stats';
    const cachedStats = await cacheHelpers.get(cacheKey);

    if (cachedStats) {
      return res.json({
        success: true,
        cached: true,
        data: cachedStats
      });
    }

    // Get fresh stats
    const [
      totalSlots,
      availableSlots,
      occupiedSlots,
      reservedSlots,
      currentlyParked,
      slotStats,
      activeReservations
    ] = await Promise.all([
      Slot.countDocuments({ enabled: true }),
      Slot.countDocuments({ status: 'available', enabled: true }),
      Slot.countDocuments({ status: 'occupied' }),
      Slot.countDocuments({ status: 'reserved' }),
      Vehicle.countDocuments({ status: 'parked' }),
      Slot.getStatistics(),
      Reservation.countDocuments({ status: 'active', expiryTime: { $gt: new Date() } })
    ]);

    const stats = {
      totalSlots,
      availableSlots,
      occupiedSlots,
      reservedSlots,
      currentlyParked,
      activeReservations,
      occupancyRate: totalSlots > 0 ? ((occupiedSlots / totalSlots) * 100).toFixed(2) : 0,
      slotStatistics: slotStats,
      lastUpdated: new Date().toISOString()
    };

    // Cache for 5 seconds
    await cacheHelpers.set(cacheKey, stats, 5);

    res.json({
      success: true,
      cached: false,
      data: stats
    });
  } catch (error) {
    logger.error(`Dashboard stats error: ${error.message}`);
    res.status(500).json({
      success: false,
      error: 'Failed to fetch dashboard statistics'
    });
  }
});

// Socket.io connection handling
io.on('connection', (socket) => {
  logger.info(`New client connected: ${socket.id}`);

  // Join admin room
  socket.on('join-admin', () => {
    socket.join('admin-room');
    logger.info(`Client ${socket.id} joined admin room`);
  });

  // Join user room
  socket.on('join-user', (data) => {
    socket.join('user-room');
    logger.info(`Client ${socket.id} joined user room`);
  });

  // Request current slot status
  socket.on('request-slot-update', async () => {
    try {
      const slots = await Slot.find({ enabled: true })
        .populate('currentVehicle', 'plateNumber entryTime')
        .sort({ zone: 1, row: 1, position: 1 });

      socket.emit('slot-update', { slots, timestamp: new Date() });
    } catch (error) {
      logger.error(`Error fetching slots: ${error.message}`);
      socket.emit('error', { message: 'Failed to fetch slot data' });
    }
  });

  // Handle disconnect
  socket.on('disconnect', () => {
    logger.info(`Client disconnected: ${socket.id}`);
  });
});

// Redis subscriber for real-time updates from CV service
redisSub.subscribe('slot-updates', 'vehicle-entry', 'vehicle-exit', (err) => {
  if (err) {
    logger.error(`Redis subscription error: ${err.message}`);
  } else {
    logger.info('Subscribed to Redis channels for real-time updates');
  }
});

redisSub.on('message', async (channel, message) => {
  try {
    const data = JSON.parse(message);
    logger.info(`Received message on channel ${channel}:`, data);

    switch (channel) {
      case 'slot-updates':
        // Broadcast slot updates to all connected clients
        io.to('admin-room').emit('slot-update', data);
        io.to('user-room').emit('slot-update', data);

        // Clear cache
        await cacheHelpers.deletePattern('slots:*');
        await cacheHelpers.delete('dashboard:stats');
        break;

      case 'vehicle-entry':
        io.to('admin-room').emit('vehicle-entry', data);
        await cacheHelpers.delete('dashboard:stats');
        break;

      case 'vehicle-exit':
        io.to('admin-room').emit('vehicle-exit', data);
        await cacheHelpers.delete('dashboard:stats');
        break;

      default:
        logger.warn(`Unknown channel: ${channel}`);
    }
  } catch (error) {
    logger.error(`Error processing Redis message: ${error.message}`);
  }
});

// Error handling middleware
app.use((err, req, res, next) => {
  logger.error(`${err.name}: ${err.message}`);
  logger.error(err.stack);

  const statusCode = res.statusCode === 200 ? 500 : res.statusCode;

  res.status(statusCode).json({
    success: false,
    message: err.message,
    stack: process.env.NODE_ENV === 'development' ? err.stack : undefined
  });
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({
    success: false,
    message: 'Route not found'
  });
});

// Connect to database and start server
const PORT = process.env.PORT || 5000;

const startServer = async () => {
  try {
    await connectDB();

    // Initialize slots from config if database is empty
    const slotCount = await Slot.countDocuments();
    if (slotCount === 0) {
      logger.info('No slots found in database, initializing from config...');
      await initializeSlotsFromConfig();
    }

    // Start cleanup cron job for expired reservations
    setInterval(async () => {
      try {
        const cleaned = await Reservation.cleanExpiredReservations();
        if (cleaned > 0) {
          logger.info(`Cleaned ${cleaned} expired reservations`);

          // Free up slots
          const expiredReservations = await Reservation.find({
            status: 'expired',
            updatedAt: { $gte: new Date(Date.now() - 60000) } // Last minute
          });

          for (const reservation of expiredReservations) {
            const slot = await Slot.findOne({ slotId: reservation.slotId });
            if (slot && slot.status === 'reserved') {
              await slot.free();
            }
          }

          await cacheHelpers.deletePattern('slots:*');
        }
      } catch (error) {
        logger.error(`Reservation cleanup error: ${error.message}`);
      }
    }, 60000); // Run every minute

    httpServer.listen(PORT, () => {
      logger.info(`🚀 Server running on port ${PORT}`);
      logger.info(`Environment: ${process.env.NODE_ENV || 'development'}`);
      logger.info(`Socket.io enabled for real-time updates`);
    });
  } catch (error) {
    logger.error(`Failed to start server: ${error.message}`);
    process.exit(1);
  }
};

// Initialize slots from configuration
async function initializeSlotsFromConfig() {
  try {
    const fs = await import('fs/promises');
    const configPath = path.join(__dirname, '../config/slots.json');
    const configData = await fs.readFile(configPath, 'utf8');
    const slotsConfig = JSON.parse(configData);

    const slotsToInsert = [];

    for (const [cameraId, config] of Object.entries(slotsConfig)) {
      if (cameraId === 'navigation_graph') continue;

      for (const slotData of config.slots) {
        slotsToInsert.push({
          slotId: slotData.id,
          zone: config.zone,
          floor: config.floor,
          row: slotData.row,
          position: slotData.position,
          type: slotData.type,
          status: 'available',
          cameraId: config.camera_id,
          coordinates: slotData.coordinates,
          enabled: true
        });
      }
    }

    if (slotsToInsert.length > 0) {
      await Slot.insertMany(slotsToInsert);
      logger.info(`Initialized ${slotsToInsert.length} slots from configuration`);
    }
  } catch (error) {
    logger.error(`Error initializing slots: ${error.message}`);
  }
}

// Export io for use in other modules
export { io };

startServer();
