import React from 'react';
import { NavLink } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  LayoutDashboard,
  Package,
  Building2,
  Users,
  Truck,
  Sparkles,
  Route,
  CalendarClock,
  Activity,
  Bell,
  Settings,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
} from 'lucide-react';
import './layout.css';

const NAV_ITEMS = [
  { path: '/manager', label: 'Overview', icon: LayoutDashboard },
  { path: '/manager/orders', label: 'Orders', icon: Package },
  { path: '/manager/pharmacies', label: 'Pharmacies', icon: Building2 },
  { path: '/manager/drivers', label: 'Drivers', icon: Users },
  { path: '/manager/vehicles', label: 'Vehicles', icon: Truck },
  { path: '/manager/scheduler', label: 'Schedule Generator', icon: Sparkles },
  { path: '/manager/routes', label: 'Routes', icon: Route },
  { path: '/manager/timetable', label: 'Timetable', icon: CalendarClock },
  { path: '/manager/monitoring', label: 'Delivery Monitoring', icon: Activity },
  { path: '/manager/notifications', label: 'Notifications', icon: Bell },
  { path: '/manager/settings', label: 'Settings', icon: Settings },
];

export const Sidebar = ({
  collapsed = false,
  onToggleCollapse,
  activePath = '/manager',
}) => {
  return (
    <aside className={`mr-sidebar ${collapsed ? 'collapsed' : ''}`}>
      {/* Brand Header */}
      <div className="mr-sidebar-brand">
        <div className="mr-logo-mark">
          <div className="mr-logo-cross" />
          <div className="mr-logo-ring animate-pulse-glow" />
        </div>
        {!collapsed && (
          <div className="mr-brand-text">
            <span className="mr-brand-title">
              MEDI<span className="text-cyan">ROUTE</span>
            </span>
            <span className="mr-brand-sub">INTELLIGENCE HUB</span>
          </div>
        )}
      </div>

      {/* Region & Hub Tag */}
      {!collapsed && (
        <div className="mr-sidebar-hub-card">
          <div className="mr-hub-header">
            <Building2 size={13} className="text-cyan" />
            <span className="mr-hub-label">HUBBALLI CENTRAL WAREHOUSE</span>
          </div>
          <div className="mr-hub-status">
            <span className="mr-pulse-dot" />
            <span className="mr-hub-details">Amargol APMC • 5 Pharmacies</span>
          </div>
        </div>
      )}

      {/* Navigation Items */}
      <nav className="mr-sidebar-nav">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activePath === item.path;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={`mr-nav-item ${isActive ? 'active' : ''}`}
              title={collapsed ? item.label : undefined}
            >
              <div className="mr-nav-icon-wrap">
                <Icon size={18} />
              </div>
              {!collapsed && <span className="mr-nav-label">{item.label}</span>}
              {isActive && (
                <motion.div
                  layoutId="activeNavIndicator"
                  className="mr-nav-active-bar"
                  transition={{ type: 'spring', stiffness: 350, damping: 30 }}
                />
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Engine Architecture Tag */}
      {!collapsed && (
        <div className="mr-sidebar-engine-badge">
          <ShieldCheck size={14} className="text-cyan" />
          <div className="mr-engine-info">
            <span className="mr-engine-title">STRICT 3-ENGINE ARCH</span>
            <span className="mr-engine-sub">WT • DAA • DBMS</span>
          </div>
        </div>
      )}

      {/* Collapse Toggle */}
      <div className="mr-sidebar-footer">
        <button
          type="button"
          className="mr-collapse-toggle"
          onClick={onToggleCollapse}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          {!collapsed && <span>Collapse Sidebar</span>}
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;

