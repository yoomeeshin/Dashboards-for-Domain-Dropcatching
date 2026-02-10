// Design System Constants
export const COLORS = {
  primary: '#24B5E5',
  primaryLight: 'rgba(36, 181, 229, 0.1)',
  primaryMedium: 'rgba(36, 181, 229, 0.55)',
  success: 'rgba(36, 181, 229)',
  successLight: 'rgba(36, 181, 229, 0.6)',
  failure: 'rgba(239, 68, 68)',
  failureLight: 'rgba(239, 68, 68, 0.28)',
  failureMedium: 'rgba(239, 68, 68, 0.6)',
  white: '#ffffff',
  slate: {
    50: '#f8fafc',
    100: '#f1f5f9',
    200: '#e2e8f0',
    300: '#cbd5e1',
    400: '#94a3b8',
    500: '#64748b',
    600: '#475569',
    700: '#334155',
    800: '#1e293b',
    900: '#0f172a',
  },
  gray: {
    100: '#f3f4f6',
    200: '#e5e7eb',
  },
};

export const SPACING = {
  xs: '0.5rem',    
  sm: '0.75rem',    
  md: '1rem',     
  lg: '1.25rem',  
  xl: '1.5rem',   
  '2xl': '2rem',  
  '3xl': '3rem',  
  '4xl': '4rem',  
};

export const BORDER_RADIUS = {
  sm: '0.375rem', 
  md: '0.5rem',     
  lg: '0.75rem',  
  xl: '1rem',      
  '2xl': '1.5rem', 
};

export const SHADOWS = {
  sm: '0 1px 2px 0 rgb(0 0 0 / 0.05)',
  md: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)',
  lg: '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)',
};

export const TYPOGRAPHY = {
  title: 'text-lg font-semibold text-slate-800',
  subtitle: 'text-sm font-medium text-slate-600',
  body: 'text-sm text-slate-700',
  caption: 'text-xs text-slate-500',
  label: 'text-sm font-medium text-slate-500',
};

export const COMPONENT_STYLES = {
  card: 'rounded-2xl border bg-white p-5 xl:p-6',
  cardSmall: 'rounded-2xl border bg-white p-4 shadow-sm',
  cardLarge: 'rounded-2xl border bg-white p-6',
  input: 'w-full rounded-lg border px-3 py-2 text-sm',
  inputSmall: 'h-9 w-72 rounded-md border px-3 text-sm outline-none focus:ring-2 focus:ring-[#24B5E5]',
  button: 'rounded-md border px-3 py-2 text-sm font-medium',
  tableHeader: 'bg-[#24B5E5]/10 text-slate-700',
  tableCell: 'px-3 py-2',
  tableRowEven: 'bg-slate-50',
};

export const LAYOUT = {
  gridCols1: 'grid grid-cols-1',
  gridCols2: 'grid grid-cols-1 xl:grid-cols-2',
  gridCols4: 'grid grid-cols-4',
  gap4: 'gap-4',
  gap6: 'gap-6',
  flexCenter: 'flex items-center',
  flexBetween: 'flex items-center justify-between',
  flexEnd: 'flex items-end justify-between',
};

export const CHART_COLORS = [
  '#24B5E5', '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
  '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF', '#4BC0C0',
  '#FF9F40', '#36A2EB', '#FFCE56', '#9966FF', '#C9CBCF'
];
