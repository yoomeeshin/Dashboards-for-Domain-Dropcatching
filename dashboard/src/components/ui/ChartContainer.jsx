import { COMPONENT_STYLES, TYPOGRAPHY } from '../../constants/design';

export default function ChartContainer({ 
  children, 
  title = "",
  className = "",
  height = "h-64",
  showTitle = true,
  titleActions = null
}) {
  return (
    <div className={`${COMPONENT_STYLES.cardLarge} ${className}`}>
      {showTitle && title && (
        <div className="flex items-end justify-between gap-4 mb-4">
          <h3 className={TYPOGRAPHY.title}>
            {title}
          </h3>
          {titleActions && (
            <div className="flex items-center gap-2">
              {titleActions}
            </div>
          )}
        </div>
      )}
      <div className={height}>
        {children}
      </div>
    </div>
  );
}

// Specialized chart container for Plotly charts
export function PlotlyChartContainer({ 
  children, 
  title = "",
  className = "",
  height = 420,
  showTitle = true,
  titleActions = null
}) {
  return (
    <div className={`w-full ${COMPONENT_STYLES.cardLarge} ${className}`} style={{ height }}>
      {showTitle && title && (
        <div className="flex items-end justify-between gap-4 mb-4">
          <h3 className={TYPOGRAPHY.title}>
            {title}
          </h3>
          {titleActions && (
            <div className="flex items-center gap-2">
              {titleActions}
            </div>
          )}
        </div>
      )}
      {children}
    </div>
  );
}
