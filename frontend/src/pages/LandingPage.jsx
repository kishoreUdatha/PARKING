import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 via-indigo-700 to-purple-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Hero Section */}
        <div className="text-center text-white mb-16">
          <h1 className="text-5xl md:text-6xl font-bold mb-6">
            Smart Parking Management
          </h1>
          <p className="text-xl md:text-2xl text-blue-100 mb-8">
            AI-Powered License Plate Recognition & Real-Time Slot Detection
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              to="/user"
              className="bg-white text-blue-600 px-8 py-4 rounded-lg text-lg font-semibold hover:bg-blue-50 transition transform hover:scale-105 shadow-xl"
            >
              Find Parking
            </Link>
            <Link
              to="/admin"
              className="bg-blue-500 text-white px-8 py-4 rounded-lg text-lg font-semibold hover:bg-blue-600 transition transform hover:scale-105 shadow-xl"
            >
              Admin Dashboard
            </Link>
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-3 gap-8 mt-16">
          <FeatureCard
            icon="🚗"
            title="Auto License Plate Recognition"
            description="YOLOv8 + PaddleOCR for accurate plate detection at entry/exit"
          />
          <FeatureCard
            icon="📹"
            title="Real-Time Slot Detection"
            description="ResNet50 classifier monitors overhead cameras for instant occupancy updates"
          />
          <FeatureCard
            icon="💳"
            title="Automated Billing"
            description="Smart fee calculation with Razorpay integration and automated receipts"
          />
          <FeatureCard
            icon="🔔"
            title="Live Updates"
            description="WebSocket-powered real-time dashboard for admins and users"
          />
          <FeatureCard
            icon="📱"
            title="Slot Reservation"
            description="Reserve your spot in advance with in-parking navigation guidance"
          />
          <FeatureCard
            icon="📊"
            title="Analytics & Reports"
            description="Revenue tracking, occupancy stats, and comprehensive reporting"
          />
        </div>

        {/* Tech Stack */}
        <div className="mt-16 text-center text-white">
          <h2 className="text-3xl font-bold mb-8">Built With Modern Technology</h2>
          <div className="flex flex-wrap justify-center gap-4">
            <TechBadge name="React" />
            <TechBadge name="Node.js" />
            <TechBadge name="MongoDB" />
            <TechBadge name="YOLOv8" />
            <TechBadge name="PyTorch" />
            <TechBadge name="Socket.io" />
            <TechBadge name="Redis" />
            <TechBadge name="Docker" />
          </div>
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, description }) {
  return (
    <div className="bg-white bg-opacity-10 backdrop-blur-lg rounded-lg p-6 text-white hover:bg-opacity-20 transition">
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-xl font-bold mb-2">{title}</h3>
      <p className="text-blue-100">{description}</p>
    </div>
  );
}

function TechBadge({ name }) {
  return (
    <span className="px-4 py-2 bg-white bg-opacity-20 backdrop-blur rounded-full text-sm font-semibold">
      {name}
    </span>
  );
}
