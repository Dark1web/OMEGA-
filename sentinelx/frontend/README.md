# SentinelX Frontend

A modern React frontend for the SentinelX disaster monitoring platform with 3D animations, smooth scrolling, and real-time features.

## 🚀 Features

- **React + TypeScript**: Modern development with type safety
- **Vite**: Lightning-fast build tool and development server
- **Tailwind CSS**: Utility-first CSS framework with custom design system
- **Framer Motion**: Smooth animations and transitions
- **Spline 3D**: Interactive 3D animations and models
- **Lenis Smooth Scroll**: Buttery smooth scrolling experience
- **Supabase Integration**: Real-time database and authentication
- **Zustand**: Lightweight state management
- **React Router**: Client-side routing
- **Recharts**: Beautiful charts and data visualization
- **Lucide Icons**: Consistent icon system
- **Dark Mode**: Full dark/light theme support

## 🎨 Design System

### Colors
- **Primary**: Blue (`#0ea5e9`)
- **Secondary**: Various contextual colors
- **Semantic Colors**: Success, Warning, Error, Info
- **Neutral**: Gray scale for text and backgrounds

### Components
- **Glass Morphism**: Backdrop blur effects
- **Gradient Backgrounds**: Beautiful color transitions
- **Hover Effects**: Interactive feedback
- **Loading States**: Smooth loading animations

## 🛠️ Setup

### Prerequisites
- Node.js 18+ 
- npm or yarn
- Supabase account and project

### Installation

1. **Install dependencies**:
   ```bash
   cd sentinelx/frontend
   npm install
   ```

2. **Environment Setup**:
   Create a `.env` file with your Supabase credentials:
   ```env
   VITE_SUPABASE_URL=https://your-project-id.supabase.co
   VITE_SUPABASE_ANON_KEY=your-anon-key
   VITE_API_URL=http://localhost:8000
   ```

3. **Start Development Server**:
   ```bash
   npm run dev
   ```

4. **Build for Production**:
   ```bash
   npm run build
   ```

## 📁 Project Structure

```
src/
├── components/          # Reusable UI components
│   ├── Layout/         # Layout components (Header, Sidebar, etc.)
│   ├── Spline/         # 3D Spline components
│   └── UI/             # Generic UI components
├── hooks/              # Custom React hooks
├── lib/                # Utilities and configurations
├── pages/              # Route components
├── store/              # State management (Zustand)
├── styles/             # Global styles and Tailwind config
└── utils/              # Helper functions
```

## 🎯 Key Components

### Spline 3D Components
- **SplineHero**: Hero section with 3D animation
- **SplineMapTransition**: Interactive map transition
- **SplineBackground**: Ambient 3D backgrounds

### Layout Components
- **DashboardLayout**: Main dashboard wrapper
- **Header**: Navigation and user controls
- **Sidebar**: Main navigation menu
- **MobileMenu**: Mobile-responsive navigation

### Pages
- **LandingPage**: Marketing homepage with Spline hero
- **LoginPage**: Authentication with 3D background
- **DashboardPage**: Main dashboard with metrics and charts
- **MapPage**: Interactive disaster map with Spline transitions

## 🔧 Configuration

### Tailwind CSS
Custom design system with:
- Extended color palette
- Custom animations
- Glass morphism utilities
- Responsive breakpoints

### Vite Configuration
- TypeScript support
- Path aliases (`@/` for `src/`)
- Proxy for API calls
- Optimized builds

### Supabase Integration
- Real-time subscriptions
- Authentication flows
- Database operations
- Row Level Security

## 🎨 Spline Integration

The frontend integrates three Spline scenes:

1. **Hero Scene**: Main landing page animation
   - URL: `https://prod.spline.design/615b9422-9985-43f6-8593-d7d7bc3b0be1/scene.splinecode`
   - Used in: Landing page hero section

2. **Map Transition**: Interactive map loading animation
   - URL: `https://prod.spline.design/2d006c9e-5bc5-42cd-9eac-88e751a2774a/scene.splinecode`
   - Used in: Map page transitions

3. **Background Scene**: Ambient background animation
   - URL: `https://prod.spline.design/c2f21412-5018-4639-85a0-38ba713da1f5/scene.splinecode`
   - Used in: Various page backgrounds

### Spline Performance Tips
- Scenes are lazy-loaded with Suspense
- Loading states provide smooth UX
- Interactive controls for user engagement

## 🔄 State Management

### Auth Store (`useAuthStore`)
- User authentication state
- Profile management
- Session handling
- Supabase integration

### App Store (`useAppStore`)
- UI state (sidebar, theme, notifications)
- Application data (alerts, reports)
- Real-time connection status

## 🎭 Animations

### Framer Motion
- Page transitions
- Component animations
- Gesture handling
- Layout animations

### Lenis Smooth Scroll
- Smooth scrolling behavior
- Programmatic scroll control
- Performance optimized

## 📱 Responsive Design

- Mobile-first approach
- Responsive navigation
- Adaptive layouts
- Touch-friendly interactions

## 🔒 Security

- Environment variable protection
- Supabase Row Level Security
- XSS protection
- CSRF prevention

## 🚀 Performance

- Code splitting with React.lazy
- Image optimization
- Bundle size optimization
- Caching strategies

## 🧪 Development

### Available Scripts
- `npm run dev`: Start development server
- `npm run build`: Build for production
- `npm run preview`: Preview production build
- `npm run lint`: Run ESLint

### Code Style
- TypeScript strict mode
- ESLint configuration
- Prettier formatting
- Import organization

## 🔧 Customization

### Adding New Pages
1. Create component in `src/pages/`
2. Add route in `App.tsx`
3. Update navigation in `Sidebar.tsx`

### Custom Animations
1. Use Framer Motion for React animations
2. Use Tailwind for CSS animations
3. Custom keyframes in `index.css`

### Theme Customization
1. Update `tailwind.config.js`
2. Modify CSS variables in `index.css`
3. Update theme toggle logic

## 📦 Dependencies

### Core
- React 18.2.0
- TypeScript 5.2.2
- Vite 5.0.0

### UI & Styling
- Tailwind CSS 3.3.6
- Framer Motion 10.16.16
- Lucide React 0.294.0

### 3D & Animations
- @splinetool/react-spline 2.2.6
- @studio-freight/lenis 1.0.34

### Data & State
- @supabase/supabase-js 2.38.5
- Zustand 4.4.7
- React Hook Form 7.48.2

### Charts & Visualization
- Recharts 2.8.0
- React Leaflet 4.2.1

## 🤝 Contributing

1. Follow the existing code style
2. Add TypeScript types for new components
3. Include responsive design considerations
4. Test on multiple devices and browsers

## 📄 License

This project is part of the SentinelX disaster monitoring platform.