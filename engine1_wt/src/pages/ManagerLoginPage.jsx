import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Mail,
  Lock,
  Eye,
  EyeOff,
  Shield,
  ArrowLeft,
  Building2,
  CheckCircle2,
  AlertCircle,
  Truck,
  Sparkles,
} from 'lucide-react';
import { FormInput } from '../components/forms/FormInput';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { useAuth } from '../context/AuthContext';
import './splitLogin.css';

export const ManagerLoginPage = () => {
  const navigate = useNavigate();
  const { loginWithCredentials, loginAs } = useAuth();

  const [email, setEmail] = useState('manager@mediroute.io');
  const [password, setPassword] = useState('MediRoute2026!');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validation
    if (!email || !email.includes('@')) {
      setError('Please provide a valid logistics manager email address.');
      return;
    }
    if (!password || password.length < 6) {
      setError('Password must contain at least 6 characters.');
      return;
    }

    setLoading(true);
    try {
      if (loginWithCredentials) {
        await loginWithCredentials({ email, password, role: 'MANAGER' });
      } else {
        loginAs('MANAGER');
      }
      navigate('/manager');
    } catch (err) {
      setError(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mr-split-login-page theme-manager">
      <div className="command-grid-bg mr-split-grid" />

      {/* LEFT SPLIT: CINEMATIC LOGISTICS COMMAND ARTWORK */}
      <div className="mr-split-art-side">
        <div className="mr-art-header">
          <div className="mr-art-brand">
            <div className="mr-art-logo-mark">
              <span className="mr-art-pulse" />
            </div>
            <span className="mr-art-title">MEDI<span className="text-cyan">ROUTE</span></span>
          </div>
          <span className="mr-art-tag">LOGISTICS COMMAND SUITE</span>
        </div>

        <div className="mr-art-center-content">
          <div className="mr-art-badge">
            <Building2 size={13} className="text-cyan" />
            <span>CENTRAL WAREHOUSE CONTROLLER</span>
          </div>
          <h2 className="mr-art-heading">
            Directing Pharmaceutical Transit Across Hubballi–Dharwad.
          </h2>
          <p className="mr-art-desc">
            Supervise warehouse resource allocation, multi-item order demands, and Google OR-Tools
            constraint routing for KIMS Hospital, Lifeline Medicos, and regional pharmacies.
          </p>

          <div className="mr-art-telemetry-box">
            <div className="mr-art-telemetry-row">
              <span className="label">ORIGIN LOGISTICS HUB</span>
              <strong className="val">APMC Commercial Yard, Amargol</strong>
            </div>
            <div className="mr-art-telemetry-row">
              <span className="label">ACTIVE FLEET CLASSES</span>
              <strong className="val">Cargo Auto • Mini Tempo • Delivery Truck</strong>
            </div>
            <div className="mr-art-telemetry-row">
              <span className="label">OPTIMIZATION GUARANTEE</span>
              <strong className="val text-cyan">Start & Return to Central Warehouse</strong>
            </div>
          </div>
        </div>

        <div className="mr-art-footer">
          <span>Engine 1 (WT) • Engine 2 (DAA) • Engine 3 (DBMS)</span>
        </div>
      </div>

      {/* RIGHT SPLIT: AUTHENTICATION FORM */}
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
            onClick={() => navigate('/login/driver')}
          >
            Switch to Driver Login →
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
              <Shield size={14} className="text-cyan" />
              <span>ROLE: DISPATCH MANAGER</span>
            </div>
            <h1 className="mr-form-title">Command Centre Sign In</h1>
            <p className="mr-form-sub">
              Enter your authorized logistics credentials to access real-time dispatch controls.
            </p>

            {error && (
              <div className="mr-form-error-alert">
                <AlertCircle size={15} />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mr-auth-form">
              <FormInput
                label="Manager Email"
                type="email"
                icon={Mail}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="manager@mediroute.in"
                required
              />

              <div className="mr-password-field-wrap">
                <FormInput
                  label="Security Password"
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
                variant="cyan"
                loading={loading}
              >
                Sign In to Command Centre
              </PrimaryButton>
            </form>

            <div className="mr-auth-notice-box">
              <span className="notice-tag">DEMO CREDENTIALS</span>
              <p>Email: <code>manager@mediroute.io</code> / <code>MediRoute2026!</code></p>
              <small>JWT authentication powered by FastAPI and MySQL.</small>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default ManagerLoginPage;
