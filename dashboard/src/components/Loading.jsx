const Loading = () => {
  const containerStyle = {
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
    alignItems: "center",
    height: "100%",
    width: "100%",
  };

  const spinnerStyle = {
    border: "6px solid rgba(0, 0, 0, 0.1)",
    borderTop: "6px solid #333",
    borderRadius: "50%",
    width: "50px",
    height: "50px",
    animation: "spin 1s linear infinite",
    marginBottom: "15px",
  };

  const textStyle = {
    fontSize: "1rem",
    color: "#333",
    fontWeight: "500",
  };

  const keyframes = `
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
  `;

  return (
    <div style={containerStyle}>
      <style>{keyframes}</style>
      <div style={spinnerStyle}></div>
      <div style={textStyle}>Loading, please wait...</div>
    </div>
  );
};

export default Loading;