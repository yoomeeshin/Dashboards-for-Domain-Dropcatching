import { COMPONENT_STYLES, TYPOGRAPHY } from '../../constants/design';

export default function Card({ 
  children, 
  className = "", 
  title = "", 
  titleClassName = "",
  size = "default",
  showTitle = true 
}) {
  const getCardStyle = () => {
    switch (size) {
      case "small":
        return COMPONENT_STYLES.cardSmall;
      case "large":
        return COMPONENT_STYLES.cardLarge;
      default:
        return COMPONENT_STYLES.card;
    }
  };

  const getTitleStyle = () => {
    const baseStyle = TYPOGRAPHY.title;
    const marginStyle = size === "small" ? "mb-4" : "mb-4";
    return `${baseStyle} ${marginStyle} ${titleClassName}`;
  };

  return (
    <div className={`${getCardStyle()} ${className}`}>
      {showTitle && title && (
        <h3 className={getTitleStyle()}>
          {title}
        </h3>
      )}
      {children}
    </div>
  );
}

// CardTitle component for more complex title layouts
export function CardTitle({ 
  children, 
  className = "",
  subtitle = "",
  actions = null 
}) {
  return (
    <div className={`flex items-end justify-between gap-4 mb-2 ${className}`}>
      <div>
        <h3 className={TYPOGRAPHY.title}>
          {children}
        </h3>
        {subtitle && (
          <p className={`mt-1 ${TYPOGRAPHY.caption}`}>
            {subtitle}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex items-center gap-2">
          {actions}
        </div>
      )}
    </div>
  );
}
