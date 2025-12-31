function ParkingGrid({ slots }) {
  // Group slots by zone
  const slotsByZone = slots.reduce((acc, slot) => {
    if (!acc[slot.zone]) {
      acc[slot.zone] = [];
    }
    acc[slot.zone].push(slot);
    return acc;
  }, {});

  const getSlotColor = (slot) => {
    if (slot.is_occupied) return 'bg-red-500 hover:bg-red-600';
    if (slot.is_reserved) return 'bg-yellow-500 hover:bg-yellow-600';
    return 'bg-green-500 hover:bg-green-600';
  };

  const getSlotIcon = (slotType) => {
    switch (slotType) {
      case 'handicap':
        return '♿';
      case 'electric':
        return '⚡';
      default:
        return '🚗';
    }
  };

  return (
    <div className="space-y-8">
      {Object.entries(slotsByZone).sort().map(([zone, zoneSlots]) => (
        <div key={zone}>
          <h4 className="text-lg font-semibold text-gray-700 mb-3">Zone {zone}</h4>
          <div className="grid grid-cols-5 sm:grid-cols-8 md:grid-cols-10 gap-3">
            {zoneSlots.map((slot) => (
              <div
                key={slot.id}
                className={`
                  ${getSlotColor(slot)}
                  text-white rounded-lg p-3
                  flex flex-col items-center justify-center
                  transition-all duration-200 cursor-pointer
                  transform hover:scale-105
                  shadow-md hover:shadow-lg
                `}
                title={`Slot ${slot.slot_number} - ${slot.status}`}
              >
                <span className="text-xs font-bold">{slot.slot_number}</span>
                <span className="text-lg">{getSlotIcon(slot.slot_type)}</span>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export default ParkingGrid;
