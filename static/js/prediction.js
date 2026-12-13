// AQI Prediction page helpers.
// JSON API endpoint documentation:
//   POST /prediction/api/predict
//   {"pm25":35,"pm10":80,"no2":40,"so2":10,"co":1.2,"o3":60,
//    "temperature":30,"humidity":55}
document.addEventListener('DOMContentLoaded', function () {
  const form = document.querySelector('form[action*="forecast"]');
  if (form) {
    form.addEventListener('submit', function () {
      const btn = form.querySelector('button[type="submit"], button');
      if (btn) { btn.disabled = true; btn.textContent = 'Predicting…'; }
    });
  }
});
