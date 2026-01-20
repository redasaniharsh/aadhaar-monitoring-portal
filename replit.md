# Update Dashboard

## Overview

A data analytics dashboard application that combines a Streamlit-based Python frontend for data visualization with a Node.js/Express backend infrastructure. The application processes time-series data (state/district/year/month statistics), performs forecasting using Facebook's Prophet library, and detects anomalies using scikit-learn's Isolation Forest algorithm. The dashboard displays interactive charts built with Plotly and supports CSV data uploads.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Hybrid Architecture Pattern
The project uses an unconventional hybrid approach where a Node.js server spawns and manages a Streamlit Python application:

- **Entry Point**: `server/index.ts` spawns Streamlit as a child process on port 5000
- **Data Processing**: `app.py` handles all data loading, cleaning, forecasting, and visualization
- **Unused React Frontend**: A full React/shadcn-ui client exists but is not actively used (the Streamlit app serves as the actual UI)

### Data Processing Pipeline
1. CSV data loaded via pandas with column normalization (lowercase, underscores)
2. Date parsing handles both numeric and string month formats
3. Required columns: `state`, `district`, `year`, `month`, `update_type`, `update_count`
4. Prophet used for time-series forecasting
5. Isolation Forest used for anomaly detection

### Database Layer
- Drizzle ORM configured for PostgreSQL
- Schema defined in `shared/schema.ts` with a basic users table
- In-memory storage fallback available in `server/storage.ts`
- Migrations output to `./migrations` directory

### Frontend Infrastructure (Dormant)
- React with TypeScript and Vite bundler
- shadcn/ui component library with Radix UI primitives
- TailwindCSS with custom theming (CSS variables for light/dark modes)
- TanStack Query for data fetching
- wouter for client-side routing

### Build System
- TypeScript compilation with path aliases (`@/` for client, `@shared/` for shared)
- Vite for client bundling with Replit-specific plugins
- esbuild for server bundling with selective dependency bundling

## External Dependencies

### Python Dependencies
- **Streamlit**: Web dashboard framework (serves on port 5000)
- **Prophet**: Facebook's time-series forecasting library
- **scikit-learn**: Machine learning (Isolation Forest for anomaly detection)
- **Plotly**: Interactive charting library
- **pandas/numpy**: Data manipulation and numerical computing

### Database
- **PostgreSQL**: Primary database (requires `DATABASE_URL` environment variable)
- **Drizzle ORM**: Type-safe database operations with Zod schema validation
- **connect-pg-simple**: Session storage for Express

### Frontend Libraries
- **Radix UI**: Comprehensive set of unstyled, accessible UI primitives
- **TailwindCSS**: Utility-first CSS framework
- **TanStack Query**: Server state management
- **Recharts**: React charting (for potential future React-based charts)

### Data Sources
The attached assets reference COVID-19 India API documentation, suggesting the dashboard may be designed to visualize pandemic-related statistics with state/district granularity.