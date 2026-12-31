# DRYAD — Drought Monitoring & Climate Analysis Platform

DRYAD is an environmental monitoring platform designed to support drought-risk screening in Oman using historical rainfall and temperature data.

## Features

- **Governorate Selection:** Explore climate indicators across different governorates in Oman.
- **Rainfall Analysis:** Review accumulated rainfall over the latest 90-day period.
- **Temperature Monitoring:** Track average temperatures and compare them with historical data.
- **Drought Risk Screening:** View an experimental risk score based on rainfall and temperature indicators.
- **Weather Forecast:** Explore a seven-day weather forecast.
- **Interactive Map:** Visualize selected locations across Oman.

## Tech Stack

- Python
- FastAPI
- HTML, CSS, JavaScript
- Open-Meteo API
- Esri World Imagery

## Installation & Setup

### Requirements
- Python 3.10 or later
- Git
- Visual Studio Code (recommended)

### Run Locally on Windows

1. Clone the repository:

   ```bash
   git clone YOUR_REPOSITORY_URL
   ```

2. Open the project folder:

   ```bash
   cd DRYAD-Next
   ```

3. Run the setup script:

   ```powershell
   .\setup.bat
   ```

4. Start the application:

   ```powershell
   .\run.bat
   ```

5. Open your browser at:

   `http://127.0.0.1:8000`

## Data Sources

- [Open-Meteo](https://open-meteo.com/)
- [Esri World Imagery](https://www.esri.com/en-us/arcgis/products/arcgis-living-atlas/overview)

## Project Status & Limitations

DRYAD is currently a prototype. Its drought-risk score is an experimental heuristic based on climate indicators, not an officially validated drought index or a trained machine-learning prediction model.

Satellite-based NDVI analysis and Google Earth Engine integration are not yet enabled.

## Future Improvements

- Integrate satellite imagery and NDVI analysis.
- Develop and validate machine-learning drought prediction models.
- Expand environmental monitoring indicators.
- Improve historical and regional drought analysis.

## License

This project is currently provided for educational and development purposes.
