import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Load pricing configuration
let pricingConfig = null;
try {
  const configPath = path.join(__dirname, '../../../config/pricing.json');
  const configData = fs.readFileSync(configPath, 'utf8');
  pricingConfig = JSON.parse(configData);
} catch (error) {
  console.error('Error loading pricing config:', error.message);
  // Fallback to default pricing
  pricingConfig = {
    currency: 'INR',
    first_hour_rate: 50,
    additional_hour_rate: 30,
    grace_period_minutes: 10,
    max_daily_charge: 500,
    slot_type_multipliers: {
      regular: 1.0,
      disabled: 0.5,
      ev_charging: 1.5,
      vip: 2.0
    },
    peak_hours: {
      enabled: false
    },
    discounts: {
      early_bird: { enabled: false },
      night_parking: { enabled: false }
    }
  };
}

/**
 * Calculate parking fee based on duration and slot type
 * @param {Date} entryTime - Vehicle entry time
 * @param {Date} exitTime - Vehicle exit time (defaults to now)
 * @param {String} slotType - Type of parking slot
 * @returns {Object} Billing details
 */
export const calculateParkingFee = (entryTime, exitTime = new Date(), slotType = 'regular') => {
  // Calculate duration in minutes
  const durationMs = exitTime - entryTime;
  const durationMinutes = Math.ceil(durationMs / (1000 * 60));

  // Apply grace period
  if (durationMinutes <= pricingConfig.grace_period_minutes) {
    return {
      duration: durationMinutes,
      baseAmount: 0,
      slotTypeCharge: 0,
      peakHourCharge: 0,
      discount: 0,
      tax: 0,
      totalAmount: 0,
      currency: pricingConfig.currency,
      breakdown: {
        gracePeriod: true,
        message: `Free parking (within ${pricingConfig.grace_period_minutes} minutes grace period)`
      }
    };
  }

  // Calculate base parking fee
  let baseAmount = 0;
  const hoursParked = Math.ceil(durationMinutes / 60);

  // First hour
  baseAmount = pricingConfig.first_hour_rate;

  // Additional hours
  if (hoursParked > 1) {
    baseAmount += (hoursParked - 1) * pricingConfig.additional_hour_rate;
  }

  // Apply slot type multiplier
  const slotMultiplier = pricingConfig.slot_type_multipliers[slotType] || 1.0;
  const slotTypeCharge = baseAmount * (slotMultiplier - 1);

  // Calculate peak hour charge
  const peakHourCharge = calculatePeakHourCharge(entryTime, exitTime, baseAmount);

  // Calculate discounts
  const discount = calculateDiscounts(entryTime, baseAmount);

  // Calculate subtotal
  let subtotal = baseAmount + slotTypeCharge + peakHourCharge - discount;

  // Apply max daily charge
  if (subtotal > pricingConfig.max_daily_charge) {
    subtotal = pricingConfig.max_daily_charge;
  }

  // Calculate tax (18% GST in India)
  const tax = subtotal * 0.18;

  // Calculate total
  const totalAmount = Math.ceil(subtotal + tax);

  return {
    duration: durationMinutes,
    durationHours: hoursParked,
    baseAmount,
    slotType,
    slotTypeCharge,
    peakHourCharge,
    discount,
    discountReason: discount > 0 ? getDiscountReason(entryTime) : null,
    subtotal,
    tax,
    totalAmount,
    currency: pricingConfig.currency,
    breakdown: {
      firstHourRate: pricingConfig.first_hour_rate,
      additionalHourRate: pricingConfig.additional_hour_rate,
      hoursCharged: hoursParked,
      slotMultiplier,
      taxRate: 0.18
    }
  };
};

/**
 * Calculate peak hour charges
 * @param {Date} entryTime
 * @param {Date} exitTime
 * @param {Number} baseAmount
 * @returns {Number} Peak hour charge
 */
const calculatePeakHourCharge = (entryTime, exitTime, baseAmount) => {
  if (!pricingConfig.peak_hours || !pricingConfig.peak_hours.enabled) {
    return 0;
  }

  const dayOfWeek = entryTime.getDay(); // 0 = Sunday, 6 = Saturday
  const isWeekend = dayOfWeek === 0 || dayOfWeek === 6;

  let peakMultiplier = 0;

  if (isWeekend && pricingConfig.peak_hours.weekends) {
    peakMultiplier = checkPeakHourMultiplier(
      entryTime,
      pricingConfig.peak_hours.weekends
    );
  } else if (!isWeekend && pricingConfig.peak_hours.weekdays) {
    peakMultiplier = checkPeakHourMultiplier(
      entryTime,
      pricingConfig.peak_hours.weekdays
    );
  }

  return baseAmount * peakMultiplier;
};

/**
 * Check if time falls in peak hours and return multiplier
 * @param {Date} time
 * @param {Object} peakConfig
 * @returns {Number} Multiplier
 */
const checkPeakHourMultiplier = (time, peakConfig) => {
  const hour = time.getHours();
  const minute = time.getMinutes();
  const timeInMinutes = hour * 60 + minute;

  for (const [key, config] of Object.entries(peakConfig)) {
    const [startHour, startMin] = config.start.split(':').map(Number);
    const [endHour, endMin] = config.end.split(':').map(Number);

    const startMinutes = startHour * 60 + startMin;
    const endMinutes = endHour * 60 + endMin;

    if (timeInMinutes >= startMinutes && timeInMinutes <= endMinutes) {
      return config.multiplier - 1; // Return additional charge multiplier
    }
  }

  return 0;
};

/**
 * Calculate applicable discounts
 * @param {Date} entryTime
 * @param {Number} baseAmount
 * @returns {Number} Discount amount
 */
const calculateDiscounts = (entryTime, baseAmount) => {
  let totalDiscount = 0;

  // Early bird discount
  if (pricingConfig.discounts?.early_bird?.enabled) {
    const [beforeHour, beforeMin] = pricingConfig.discounts.early_bird.before
      .split(':')
      .map(Number);
    const entryHour = entryTime.getHours();
    const entryMinute = entryTime.getMinutes();
    const entryMinutes = entryHour * 60 + entryMinute;
    const beforeMinutes = beforeHour * 60 + beforeMin;

    if (entryMinutes < beforeMinutes) {
      const discountPercent = pricingConfig.discounts.early_bird.discount_percent;
      totalDiscount += (baseAmount * discountPercent) / 100;
    }
  }

  // Night parking discount
  if (pricingConfig.discounts?.night_parking?.enabled) {
    const [afterHour, afterMin] = pricingConfig.discounts.night_parking.after
      .split(':')
      .map(Number);
    const entryHour = entryTime.getHours();
    const entryMinute = entryTime.getMinutes();
    const entryMinutes = entryHour * 60 + entryMinute;
    const afterMinutes = afterHour * 60 + afterMin;

    if (entryMinutes >= afterMinutes) {
      const discountPercent = pricingConfig.discounts.night_parking.discount_percent;
      totalDiscount += (baseAmount * discountPercent) / 100;
    }
  }

  return totalDiscount;
};

/**
 * Get discount reason description
 * @param {Date} entryTime
 * @returns {String} Discount reason
 */
const getDiscountReason = (entryTime) => {
  const reasons = [];

  if (pricingConfig.discounts?.early_bird?.enabled) {
    const [beforeHour] = pricingConfig.discounts.early_bird.before.split(':');
    if (entryTime.getHours() < parseInt(beforeHour)) {
      reasons.push(`Early Bird (${pricingConfig.discounts.early_bird.discount_percent}% off)`);
    }
  }

  if (pricingConfig.discounts?.night_parking?.enabled) {
    const [afterHour] = pricingConfig.discounts.night_parking.after.split(':');
    if (entryTime.getHours() >= parseInt(afterHour)) {
      reasons.push(`Night Parking (${pricingConfig.discounts.night_parking.discount_percent}% off)`);
    }
  }

  return reasons.join(', ');
};

/**
 * Format currency amount
 * @param {Number} amount
 * @returns {String} Formatted amount
 */
export const formatCurrency = (amount) => {
  return `${pricingConfig.symbol || '₹'}${amount.toFixed(2)}`;
};

/**
 * Get pricing configuration
 * @returns {Object} Pricing config
 */
export const getPricingConfig = () => {
  return pricingConfig;
};

export default {
  calculateParkingFee,
  formatCurrency,
  getPricingConfig
};
