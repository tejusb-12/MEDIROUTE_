import React from 'react';
import { Search, X } from 'lucide-react';
import './forms.css';

export const SearchBar = ({
  value,
  onChange,
  onClear,
  placeholder = 'Search records, orders, pharmacies...',
  className = '',
  size = 'md', // sm, md, lg
}) => {
  return (
    <div className={`mr-search-bar mr-search-${size} ${className}`}>
      <Search size={16} className="mr-search-icon" />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="mr-search-input"
      />
      {value && (
        <button
          type="button"
          onClick={onClear || (() => onChange(''))}
          className="mr-search-clear"
          aria-label="Clear search"
        >
          <X size={14} />
        </button>
      )}
    </div>
  );
};

export default SearchBar;

