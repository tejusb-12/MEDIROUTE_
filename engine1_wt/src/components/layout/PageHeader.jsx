import React from 'react';
import './layout.css';

export const PageHeader = ({
  title,
  subtitle,
  badge,
  breadcrumbs = [], // [{ label: 'Dashboard', href: '#' }, { label: 'Orders' }]
  actions,
  className = '',
}) => {
  return (
    <div className={`mr-page-header ${className}`}>
      <div className="mr-page-header-content">
        {breadcrumbs.length > 0 && (
          <nav className="mr-breadcrumbs" aria-label="Breadcrumb">
            {breadcrumbs.map((crumb, idx) => (
              <span key={idx} className="mr-breadcrumb-item">
                {crumb.href ? (
                  <a href={crumb.href}>{crumb.label}</a>
                ) : (
                  <span>{crumb.label}</span>
                )}
                {idx < breadcrumbs.length - 1 && <span className="mr-breadcrumb-sep">/</span>}
              </span>
            ))}
          </nav>
        )}
        <div className="mr-page-header-title-row">
          <div className="mr-page-header-titles">
            <h1 className="mr-page-title">{title}</h1>
            {badge && <div className="mr-page-badge-wrap">{badge}</div>}
          </div>
          {actions && <div className="mr-page-actions">{actions}</div>}
        </div>
        {subtitle && <p className="mr-page-subtitle">{subtitle}</p>}
      </div>
    </div>
  );
};

export const SectionHeader = ({
  title,
  subtitle,
  actions,
  badge,
  className = '',
}) => {
  return (
    <div className={`mr-section-header ${className}`}>
      <div className="mr-section-header-left">
        <div className="mr-section-title-wrap">
          <h2 className="mr-section-title">{title}</h2>
          {badge && <div className="mr-section-badge-wrap">{badge}</div>}
        </div>
        {subtitle && <p className="mr-section-subtitle">{subtitle}</p>}
      </div>
      {actions && <div className="mr-section-actions">{actions}</div>}
    </div>
  );
};

export default PageHeader;

