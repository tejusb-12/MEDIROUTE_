import React, { useState, useEffect } from 'react';
import { Menu, Radio, Sparkles, Plus } from 'lucide-react';
import { SearchBar } from '../forms/SearchBar';
import { PrimaryButton, SecondaryButton } from '../common/PrimaryButton';
import { NotificationBell, ProfileMenu } from './NotificationBell';
import './layout.css';

export const TopNavigation = ({
  onMobileMenuToggle,
  onOpenNewOrder,
  onTriggerReplan,
  user,
  onLogout,
  onSwitchRole,
  notifications = [],
  unreadCount = 0,
}) => {
  const [currentTime, setCurrentTime] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setCurrentTime(
        now.toLocaleTimeString('en-IN', {
          timeZone: 'Asia/Kolkata',
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        })
      );
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="mr-top-nav">
      <div className="mr-top-nav-left">
        <button
          type="button"
          className="mr-mobile-menu-btn"
          onClick={onMobileMenuToggle}
          aria-label="Toggle navigation menu"
        >
          <Menu size={20} />
        </button>

        <div className="mr-search-container">
          <SearchBar
            value={searchQuery}
            onChange={setSearchQuery}
            placeholder="Search orders, pharmacies, vehicle fleet (Ctrl+K)..."
            size="sm"
          />
        </div>
      </div>

      <div className="mr-top-nav-center">
        <div className="mr-telemetry-pill">
          <Radio size={12} className="text-cyan animate-pulse-glow" />
          <span className="mr-telemetry-status">HUBBALLI DISPATCH NETWORK</span>
          <span className="mr-telemetry-time">{currentTime} IST</span>
        </div>
      </div>

      <div className="mr-top-nav-right">
        {onTriggerReplan && (
          <SecondaryButton
            size="sm"
            variant="outline"
            icon={Sparkles}
            onClick={onTriggerReplan}
            className="hidden-mobile"
          >
            Re-plan Routes
          </SecondaryButton>
        )}

        {onOpenNewOrder && (
          <PrimaryButton
            size="sm"
            variant="cyan"
            icon={Plus}
            onClick={onOpenNewOrder}
            className="hidden-mobile"
          >
            New Order
          </PrimaryButton>
        )}

        <div className="mr-nav-divider" />

        <NotificationBell
          notifications={notifications}
          unreadCount={unreadCount}
          onMarkAllRead={() => console.log('All read')}
        />

        <ProfileMenu
          user={user}
          onLogout={onLogout}
          onSwitchRole={onSwitchRole}
        />
      </div>
    </header>
  );
};

export default TopNavigation;

