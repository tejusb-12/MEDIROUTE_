import React, { useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Compass,
  Truck,
  Building2,
  ArrowRight,
  ShieldCheck,
  Monitor,
  Activity,
  Layers,
  MapPin,
  Clock,
  Sparkles,
  ChevronDown,
  Cpu,
  Database,
  CheckCircle2,
} from 'lucide-react';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { useAuth } from '../context/AuthContext';
import './landingPage.css';

export const LandingPage = () => {
  const navigate = useNavigate();
  const { loginAs } = useAuth();
  const roleSectionRef = useRef(null);

  const scrollToRoles = () => {
    roleSectionRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSelectRole = (role) => {
    loginAs(role);
    if (role === 'MANAGER') {
      navigate('/login/manager');
    } else {
      navigate('/login/driver');
    }
  };

  return (
    <div className="mr-landing-page theme-manager">
      {/* Background Ambience & Grid */}
      <div className="mr-landing-glow-orb orb-1" />
      <div className="mr-landing-glow-orb orb-2" />
      <div className="command-grid-bg mr-landing-grid" />

      {/* Navigation Header */}
      <header className="mr-landing-nav">
        <div className="mr-landing-brand">
          <div className="mr-landing-logo-ring animate-pulse-glow" />
          <div className="mr-landing-logo-mark">
            <span className="mr-logo-pulse" />
          </div>
          <div className="mr-landing-titles">
            <span className="mr-landing-title">
              MEDI<span className="text-cyan">ROUTE</span>
            </span>
            <span className="mr-landing-badge">LOGISTICS INTELLIGENCE HUB</span>
          </div>
        </div>

        <div className="mr-landing-nav-actions">
          <SecondaryButton
            size="sm"
            variant="ghost"
            icon={Layers}
            onClick={() => navigate('/components')}
          >
            Design System
          </SecondaryButton>
          <SecondaryButton
            size="sm"
            variant="outline"
            onClick={() => navigate('/login/manager')}
          >
            Manager Portal
          </SecondaryButton>
          <PrimaryButton
            size="sm"
            variant="cyan"
            onClick={scrollToRoles}
          >
            Get Started
          </PrimaryButton>
        </div>
      </header>

      {/* Full-Screen Hero Section */}
      <main className="mr-landing-hero">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
          className="mr-hero-badge-wrap"
        >
          <span className="mr-hero-badge">
            <Compass size={13} className="text-cyan" />
            <span>HUBBALLI–DHARWAD PHARMACEUTICAL TRANSIT NETWORK</span>
          </span>
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 22 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
          className="mr-hero-headline"
        >
          Intelligent Medicine Distribution.{' '}
          <span className="mr-hero-gradient-text">Optimised Routes.</span>{' '}
          Reliable Operations.
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.16, ease: [0.16, 1, 0.3, 1] }}
          className="mr-hero-subhead"
        >
          MediRoute delivers mathematical precision to healthcare supply chains. Built strictly on
          a three-engine architecture combining Web Technology, Google OR-Tools constraint routing,
          and robust MySQL data persistence across the twin cities of Hubballi and Dharwad.
        </motion.p>

        {/* Hero CTA Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.22 }}
          className="flex items-center gap-4 mb-8"
          style={{ marginBottom: 'var(--mr-space-8)' }}
        >
          <PrimaryButton
            size="lg"
            variant="cyan"
            icon={ArrowRight}
            iconPosition="right"
            onClick={scrollToRoles}
          >
            Get Started Now
          </PrimaryButton>
          <SecondaryButton
            size="lg"
            variant="outline"
            icon={Monitor}
            onClick={() => navigate('/manager')}
          >
            Launch Command Centre
          </SecondaryButton>
        </motion.div>

        {/* CINEMATIC ANIMATED ROUTE NETWORK & WAREHOUSE VISUAL */}
        <motion.section
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.6, delay: 0.28 }}
          className="mr-network-visual-container telemetry-card"
        >
          <div className="mr-network-header">
            <div className="flex items-center gap-2">
              <span className="mr-pulse-dot" />
              <span className="mr-network-status-text">LIVE ROUTE TOPOLOGY • PB ROAD CORRIDOR</span>
            </div>
            <div className="flex items-center gap-3">
              <span className="mr-network-hub-pill">
                <Building2 size={12} className="text-cyan" /> Hubballi Central Warehouse (APMC Amargol)
              </span>
            </div>
          </div>

          {/* SVG Animated Route Graph */}
          <div className="mr-network-canvas-wrap">
            <svg viewBox="0 0 900 280" className="mr-network-svg" fill="none">
              <defs>
                <linearGradient id="routeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#35C8E8" />
                  <stop offset="50%" stopColor="#3978F6" />
                  <stop offset="100%" stopColor="#20C997" />
                </linearGradient>
                <filter id="nodeGlow" x="-20%" y="-20%" width="140%" height="140%">
                  <feDropShadow dx="0" dy="0" stdDeviation="4" floodColor="#35C8E8" floodOpacity="0.6" />
                </filter>
              </defs>

              {/* Transit Corridor Vectors */}
              <path d="M 450,140 Q 280,70 120,60" stroke="#263750" strokeWidth="2" strokeDasharray="4 4" />
              <path d="M 450,140 Q 300,180 180,220" stroke="#263750" strokeWidth="2" strokeDasharray="4 4" />
              <path d="M 450,140 L 320,190" stroke="#263750" strokeWidth="2" strokeDasharray="4 4" />
              <path d="M 450,140 Q 620,80 760,70" stroke="#263750" strokeWidth="2" strokeDasharray="4 4" />
              <path d="M 450,140 Q 640,190 780,210" stroke="#263750" strokeWidth="2" strokeDasharray="4 4" />

              {/* Active Glowing Flow Lines */}
              <path d="M 450,140 Q 280,70 120,60" stroke="url(#routeGrad)" strokeWidth="2.5" className="mr-animated-flow" />
              <path d="M 450,140 Q 620,80 760,70" stroke="url(#routeGrad)" strokeWidth="2.5" className="mr-animated-flow-rev" />

              {/* Central Warehouse Node (Single Origin & Return) */}
              <g transform="translate(450, 140)">
                <circle r="26" fill="rgba(53, 200, 232, 0.12)" stroke="#35C8E8" strokeWidth="2" filter="url(#nodeGlow)" />
                <circle r="12" fill="#111C2E" stroke="#35C8E8" strokeWidth="2" />
                <circle r="5" fill="#20C997" />
                <text y="42" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="800" letterSpacing="0.05em">
                  CENTRAL WAREHOUSE
                </text>
                <text y="54" textAnchor="middle" fill="#94A3B8" fontSize="9">
                  APMC Amargol (15.3920° N)
                </text>
              </g>

              {/* 5 Pharmacy Nodes */}
              {/* 1. KIMS Vidyanagar */}
              <g transform="translate(120, 60)">
                <circle r="16" fill="#111C2E" stroke="#3978F6" strokeWidth="1.5" />
                <circle r="4" fill="#35C8E8" />
                <text y="-22" textAnchor="middle" fill="#F0F4FC" fontSize="10.5" fontWeight="700">KIMS LifeCare</text>
                <text y="-10" textAnchor="middle" fill="#64748B" fontSize="8.5">Vidyanagar (09:00 - 11:30)</text>
              </g>

              {/* 2. Lifeline Court Circle */}
              <g transform="translate(180, 220)">
                <circle r="16" fill="#111C2E" stroke="#3978F6" strokeWidth="1.5" />
                <circle r="4" fill="#35C8E8" />
                <text y="28" textAnchor="middle" fill="#F0F4FC" fontSize="10.5" fontWeight="700">Lifeline Medicos</text>
                <text y="40" textAnchor="middle" fill="#64748B" fontSize="8.5">Court Circle (10:00 - 13:00)</text>
              </g>

              {/* 3. City Health CBT */}
              <g transform="translate(320, 190)">
                <circle r="14" fill="#111C2E" stroke="#3978F6" strokeWidth="1.5" />
                <circle r="4" fill="#35C8E8" />
                <text y="26" textAnchor="middle" fill="#F0F4FC" fontSize="10.5" fontWeight="700">City Health</text>
                <text y="38" textAnchor="middle" fill="#64748B" fontSize="8.5">CBT Road (11:00 - 14:00)</text>
              </g>

              {/* 4. Dharwad Central MedStore */}
              <g transform="translate(760, 70)">
                <circle r="16" fill="#111C2E" stroke="#20C997" strokeWidth="1.5" />
                <circle r="4" fill="#20C997" />
                <text y="-22" textAnchor="middle" fill="#F0F4FC" fontSize="10.5" fontWeight="700">Dharwad Central</text>
                <text y="-10" textAnchor="middle" fill="#64748B" fontSize="8.5">Subhas Rd (12:00 - 15:30)</text>
              </g>

              {/* 5. Jubilee Circle Pharma */}
              <g transform="translate(780, 210)">
                <circle r="16" fill="#111C2E" stroke="#20C997" strokeWidth="1.5" />
                <circle r="4" fill="#20C997" />
                <text y="28" textAnchor="middle" fill="#F0F4FC" fontSize="10.5" fontWeight="700">Jubilee Circle Pharma</text>
                <text y="40" textAnchor="middle" fill="#64748B" fontSize="8.5">PB Road (13:30 - 17:00)</text>
              </g>
            </svg>
          </div>

          {/* Delivery Vehicle Visual Grid */}
          <div className="mr-vehicles-showcase-grid">
            <div className="mr-vehicle-badge-card">
              <div className="mr-veh-icon-box auto-box">
                <Truck size={18} />
              </div>
              <div className="mr-veh-meta">
                <strong>Cargo Auto (Class A)</strong>
                <span>400 kg Capacity • Agile CBT & Bazaar Streets</span>
              </div>
            </div>

            <div className="mr-vehicle-badge-card">
              <div className="mr-veh-icon-box tempo-box">
                <Truck size={18} />
              </div>
              <div className="mr-veh-meta">
                <strong>Mini Tempo (Class B)</strong>
                <span>1,000 kg Capacity • Suburban PB Road Transit</span>
              </div>
            </div>

            <div className="mr-vehicle-badge-card">
              <div className="mr-veh-icon-box truck-box">
                <Truck size={18} />
              </div>
              <div className="mr-veh-meta">
                <strong>Delivery Truck (Class C)</strong>
                <span>2,500 kg Capacity • Hubballi-to-Dharwad Bulk Transit</span>
              </div>
            </div>
          </div>
        </motion.section>

        {/* SECTION B: ROLE SELECTION (TARGET OF GET STARTED) */}
        <section className="mr-role-selection-section" ref={roleSectionRef} id="role-selection">
          <div className="mr-role-section-intro">
            <span className="mr-section-kicker">ACCESS CONTROL GATEWAY</span>
            <h2 className="mr-section-headline">Select Your Operational Role</h2>
            <p className="mr-section-subhead">
              Choose your role to access role-specific workflows and dashboards tailored for Hubballi–Dharwad logistics.
            </p>
          </div>

          <div className="mr-role-cards-container">
            {/* MANAGER CARD */}
            <motion.div
              whileHover={{ y: -8, scale: 1.015 }}
              transition={{ duration: 0.22 }}
              onClick={() => handleSelectRole('MANAGER')}
              className="mr-role-card mr-role-manager"
            >
              <div className="mr-role-card-banner">
                <span className="mr-role-tag">ROLE: LOGISTICS MANAGER</span>
                <span className="mr-role-theme-tag">DARK COMMAND CENTRE</span>
              </div>
              <div className="mr-role-card-body">
                <div className="mr-role-icon-box box-manager">
                  <Monitor size={30} />
                </div>
                <h3 className="mr-role-title">Manager Command Centre</h3>
                <p className="mr-role-desc">
                  Manage orders, resources and delivery schedules. Ingest ~18 medicine orders,
                  supervise 5 pharmacies, trigger Google OR-Tools constraint routing, and monitor real-time delivery events.
                </p>

                <ul className="mr-role-features">
                  <li>• High-density telemetry & operational KPIs</li>
                  <li>• Dynamic CVRPTW solver with fallback preservation</li>
                  <li>• Fleet management (Cargo Auto, Mini Tempo, Truck)</li>
                  <li>• Instant delivery notification feed from active drivers</li>
                </ul>

                <PrimaryButton
                  fullWidth
                  variant="cyan"
                  icon={ArrowRight}
                  iconPosition="right"
                  size="lg"
                  onClick={() => handleSelectRole('MANAGER')}
                >
                  Enter Manager Command Centre
                </PrimaryButton>
              </div>
            </motion.div>

            {/* DRIVER CARD */}
            <motion.div
              whileHover={{ y: -8, scale: 1.015 }}
              transition={{ duration: 0.22 }}
              onClick={() => handleSelectRole('DRIVER')}
              className="mr-role-card mr-role-driver"
            >
              <div className="mr-role-card-banner banner-driver">
                <span className="mr-role-tag tag-driver">ROLE: LOGISTICS DRIVER</span>
                <span className="mr-role-theme-tag tag-light">CLEAN LIGHT FIELD APP</span>
              </div>
              <div className="mr-role-card-body">
                <div className="mr-role-icon-box box-driver">
                  <Truck size={30} />
                </div>
                <h3 className="mr-role-title">Driver Mobile Field App</h3>
                <p className="mr-role-desc">
                  View assigned routes and complete deliveries. Touch-optimized daylight interface
                  showing only your assigned vehicle, ordered delivery stops, pharmacy contacts, and one-tap delivery proof.
                </p>

                <ul className="mr-role-features">
                  <li>• Mobile-first ergonomics with &gt;48px touch controls</li>
                  <li>• Sequential stop navigation with arrival ETAs</li>
                  <li>• Instant delivery proof & manager dispatch sync</li>
                  <li>• Daylight-optimized clean high-contrast palette</li>
                </ul>

                <PrimaryButton
                  fullWidth
                  variant="blue"
                  icon={ArrowRight}
                  iconPosition="right"
                  size="lg"
                  onClick={() => handleSelectRole('DRIVER')}
                >
                  Launch Driver Field Interface
                </PrimaryButton>
              </div>
            </motion.div>
          </div>
        </section>

        <section className="mr-engine-banner">
          <div className="mr-engine-banner-header">
            <ShieldCheck size={18} className="text-cyan" />
            <h4 className="mr-engine-banner-title">THREE-ENGINE ARCHITECTURE</h4>
          </div>
          <div className="mr-engine-banner-grid">
            <div className="mr-engine-card">
              <div className="mr-engine-tag">ENGINE 1</div>
              <h5>Web Technology (WT)</h5>
              <p>React, Vite, Leaflet/OpenStreetMap, and dispatch dashboards.</p>
            </div>
            <div className="mr-engine-card">
              <div className="mr-engine-tag">ENGINE 2</div>
              <h5>Algorithms (DAA)</h5>
              <p>Python, Dijkstra shortest paths, and Google OR-Tools VRPTW solver.</p>
            </div>
            <div className="mr-engine-card">
              <div className="mr-engine-tag">ENGINE 3</div>
              <h5>Database (DBMS)</h5>
              <p>MySQL relational schema, foreign-key constraints, and audit logs.</p>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="mr-landing-footer">
        <p>MEDIROUTE © 2026 • The Logistics Intelligence Hub • Hubballi–Dharwad, Karnataka</p>
        <p className="mr-footer-sub">Operating strictly from single Central Warehouse at APMC Amargol</p>
      </footer>
    </div>
  );
};

export default LandingPage;
