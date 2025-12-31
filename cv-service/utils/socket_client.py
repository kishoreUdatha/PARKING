"""
Socket.IO client for real-time communication with backend
"""

import socketio
from loguru import logger
from typing import Dict, Any


class SocketIOClient:
    """Socket.IO client for communication with backend"""

    def __init__(self, backend_url: str):
        """
        Initialize Socket.IO client

        Args:
            backend_url: Backend server URL
        """
        self.backend_url = backend_url
        self.sio = socketio.AsyncClient()

        # Setup event handlers
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup Socket.IO event handlers"""

        @self.sio.event
        async def connect():
            logger.info(f"Connected to backend at {self.backend_url}")

        @self.sio.event
        async def disconnect():
            logger.warning("Disconnected from backend")

        @self.sio.event
        async def connect_error(data):
            logger.error(f"Connection error: {data}")

    async def connect(self):
        """Connect to backend"""
        try:
            await self.sio.connect(self.backend_url)
            logger.info("Socket.IO client connected")
        except Exception as e:
            logger.error(f"Failed to connect to backend: {e}")
            raise

    async def disconnect(self):
        """Disconnect from backend"""
        if self.sio.connected:
            await self.sio.disconnect()
            logger.info("Socket.IO client disconnected")

    async def emit(self, event: str, data: Dict[str, Any]):
        """
        Emit event to backend

        Args:
            event: Event name
            data: Event data
        """
        try:
            if self.sio.connected:
                await self.sio.emit(event, data)
                logger.debug(f"Emitted event {event}")
            else:
                logger.warning(f"Cannot emit {event}, not connected")
        except Exception as e:
            logger.error(f"Error emitting event {event}: {e}")
