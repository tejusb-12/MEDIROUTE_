import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Truck,
  Lock,
  Eye,
  EyeOff,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
  Building2,
  Navigation,
} from 'lucide-react';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { useAuth } from '../context/AuthContext';
import { DEV_DRIVERS } from '../fixtures/fleetData';
import './splitLogin.css';

export const DriverLoginPage = () => {
  const navigate = useNavigate();
  const { loginWithCredentials, loginAs } = useAuth();

  const [selectedDriverId, setSelectedDriverId] = useState('DRV-01');
  const [password, setPassword] = useState('MediRoute2026!');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const activeDriverObj = DEV_DRIVERS.find((d) => d.id === selectedDriverId) || DEV_DRIVERS[0];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!password) {
      setError('Please provide your driver access PIN/password.');
      return;
    }

    setLoading(true);
    try {
      const emailMap = {
        'DRV-01': 'rajesh@mediroute.io',
        'DRV-02': 'anand@mediroute.io',
        'DRV-03': 'suresh@mediroute.io',
      };
      const driverEmail = emailMap[selectedDriverId] || 'rajesh@mediroute.io';
      if (loginWithCredentials) {
        await loginWithCredentials({ email: driverEmail, password, role: 'DRIVER' });
      } else {
        await loginAs('DRIVER', {
          id: activeDriverObj.id,
          name: activeDriverObj.name,
          vehicle: activeDriverObj.assignedVehicleName,
        });
      }
      navigate('/driver');
    } catch (err) {
      setError(err.message || 'Driver authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mr-split-login-page theme-manager">
      <div className="command-grid-bg mr-split-grid" />

      {/* LEFT SPLIT: DRIVER TRANSIT ARTWORK */}
      <div className="mr-split-art-side driver-art-side">
        <div className="mr-art-header">
          <div className="mr-art-brand">
            <div className="mr-art-logo-mark driver-logo-mark">
              <span className="mr-art-pulse" />
            </div>
            <span className="mr-art-title">MEDI<span className="text-cyan">ROUTE</span></span>
          </div>
          <span className="mr-art-tag">FIELD DRIVER PORTAL</span>
        </div>

        <div className="mr-art-center-content">
          <div className="mr-art-badge">
            <Truck size={13} className="text-cyan" />
            <span>MOBILE TRANSIT RUNNER</span>
          </div>
          <h2 className="mr-art-heading">
            Turn-by-Turn Medicine Delivery Across Hubballi–Dharwad.
          </h2>
          <p className="mr-art-desc">
            Direct connection between the Central Warehouse and partner pharmacies. View your assigned
            vehicle, sequenced stops, medicine demands, and one-tap delivery confirmations.
          </p>

          <div className="mr-art-telemetry-box">
            <div className="mr-art-telemetry-row">
              <span className="label">ACTIVE DRIVER CALLSIGN</span>
              <strong className="val text-cyan">{activeDriverObj.name} ({activeDriverObj.id})</strong>
            </div>
            <div className="mr-art-telemetry-row">
              <span className="label">ASSIGNED VEHICLE</span>
              <strong className="val">{activeDriverObj.assignedVehicleName}</strong>
            </div>
            <div className="mr-art-telemetry-row">
              <span className="label">SHIFT LIMIT</span>
              <strong className="val">8-Hour Operating Ceiling ({activeDriverObj.shiftStart} - {activeDriverObj.shiftEnd})</strong>
            </div>
          </div>
        </div>

        <div className="mr-art-footer">
          <span>Engine 1 (WT) • Mobile-First Responsive Field App</span>
        </div>
      </div>

      {/* RIGHT SPLIT: DRIVER AUTH FORM */}
      <div className="mr-split-form-side">
        <div className="mr-form-header-bar">
          <SecondaryButton
            size="sm"
            variant="ghost"
            icon={ArrowLeft}
            onClick={() => navigate('/')}
          >
            Back to Home
          </SecondaryButton>
          <button
            type="button"
            className="mr-switch-link"
            onClick={() => navigate('/login/manager')}
          >
            Switch to Manager Login →
          </button>
        </div>

        <div className="mr-form-card-wrap">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="mr-form-card"
          >
            <div className="mr-form-badge">
              <Truck size={14} className="text-cyan" />
              <span>ROLE: COURIER / DRIVER</span>
            </div>
            <h1 className="mr-form-title">Driver Mobile Sign In</h1>
            <p className="mr-form-sub">
              Authenticate to load your vehicle assignment and delivery stop sequence.
            </p>

            {error && (
              <div className="mr-form-error-alert">
                <AlertCircle size={15} />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mr-auth-form">
              <SelectField
                label="Select Driver Identity"
                value={selectedDriverId}
                onChange={(e) => setSelectedDriverId(e.target.value)}
                options={DEV_DRIVERS.map((d) => ({
                  value: d.id,
                  label: `${d.name} — ${d.assignedVehicleName.split(' ')[0]} ${d.assignedVehicleName.split(' ')[1]}`,
                }))}
                hint="Selecting a driver simulates their unique route assignment"
              />

              <div className="mr-password-field-wrap">
                <FormInput
                  label="Driver PIN / Access Password"
                  type={showPassword ? 'text' : 'password'}
                  icon={Lock}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  required
                />
                <button
                  type="button"
                  className="mr-password-toggle-btn"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>

              <PrimaryButton
                type="submit"
                fullWidth
                size="lg"
                variant="blue"
                loading={loading}
              >
                Access Driver Field App
              </PrimaryButton>
            </form>

            <div className="mr-auth-notice-box">
              <span className="notice-tag">DEMO CREDENTIALS</span>
              <p>Password: <code>MediRoute2026!</code> (Select any active Hubballi driver)</p>
              <small>JWT authentication powered by FastAPI and MySQL.</small>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default DriverLoginPage;
