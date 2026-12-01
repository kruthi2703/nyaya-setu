// Where the backend lives. Local testing uses your own computer; the live site uses Render.
const API_ORIGIN = ["localhost", "127.0.0.1"].includes(window.location.hostname)
  ? "http://127.0.0.1:5001"
  : "https://nyaya-setu-api-2gw1.onrender.com";
