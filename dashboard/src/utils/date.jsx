// Gets today date
export const getToday = () => {
  const today = new Date();
  const day = String(today.getDate()).padStart(2, "0");
  const month = String(today.getMonth() + 1).padStart(2, "0"); // Months are 0-based
  const year = today.getFullYear();
  return `${year}-${month}-${day}`;
};

// Gets the date from a month ago
export const getOneMonthAgo = () => {
  const today = new Date();
  const pastDate = new Date(today);
  pastDate.setDate(today.getDate() - 30);
  const day = String(pastDate.getDate()).padStart(2, "0");
  const month = String(pastDate.getMonth() + 1).padStart(2, "0");
  const year = pastDate.getFullYear();
  return `${year}-${month}-${day}`;
};

//Gets a date X days before the given date
export const getDaysBeforeDate = (dateString, days) => {
  const date = new Date(dateString);
  const pastDate = new Date(date);
  pastDate.setDate(date.getDate() - days);
  const day = String(pastDate.getDate()).padStart(2, "0");
  const month = String(pastDate.getMonth() + 1).padStart(2, "0");
  const year = pastDate.getFullYear();
  return `${year}-${month}-${day}`;
};