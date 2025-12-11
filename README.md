# Neonatal Oxygen Dissociation Curve (ODC) Annotation Tool

A minimal local Dash-based application to visualize neonatal oxygen dissociation curves, patient datapoints, and predicted curves using the Hill equation.

## Features

- **Reference Curve Visualization**: Display neonatal reference oxygen dissociation curve
- **Patient Datapoints**: Visualize patient measurements with hemoglobin levels and shift parameters
- **Predicted Curves**: Calculate and display patient-specific curves using Hill equation: `predicted_p50 = reference_p50 + patient_shift`
- **Interactive Annotation**: Click on datapoints to include/exclude them from analysis
- **Data Export**: Save annotated dataset with inclusion/exclusion flags to CSV

## Installation

1. Clone the repository:
```bash
git clone https://github.com/starshrimp/odc-annotation-tool.git
cd odc-annotation-tool
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Data Format

### Patient Data CSV
Required columns:
- `Anon.Patient_ID`: Patient identifier
- `PiO2(kPa)`: Inspired partial pressure of oxygen (kPa)
- `SpO2(%)`: Oxygen saturation percentage
- `Hb`: Hemoglobin level
- `shift`: Patient-specific p50 shift parameter
- `shunt`: Shunt fraction

Example:
```csv
Anon.Patient_ID,PiO2(kPa),SpO2(%),Hb,shift,shunt
P001,5.0,92.5,12.5,0.3,0.15
P001,4.5,88.2,12.5,0.3,0.15
```

### Reference Curve CSV
Required columns:
- `PO2 (kPa)`: Partial pressure of oxygen
- `SO2 (%)`: Oxygen saturation percentage

Example:
```csv
PO2 (kPa),SO2 (%)
0.7996,4.27
1.0664,8.85
1.3332,13.88
```

## Usage

1. Prepare your data files:
   - `patient_data.csv` - Patient measurements
   - `reference_curve.csv` - Reference neonatal ODC curve

2. Run the application:
```bash
python app.py
```

3. Open your browser to `http://127.0.0.1:8050`

4. Interact with the visualization:
   - **Click on any patient datapoint** to toggle between included (circle) and excluded (X)
   - **View predicted curves** calculated for each patient based on their shift parameter
   - **Click "Export Annotated Data"** to save the current annotation state
   - **Click "Reset All"** to include all datapoints again

## How It Works

### Hill Equation
The oxygen dissociation curve is modeled using the Hill equation:

```
SO2 = (PO2^n) / (p50^n + PO2^n) × 100
```

Where:
- `SO2`: Oxygen saturation (%)
- `PO2`: Partial pressure of oxygen (kPa)
- `p50`: Partial pressure at 50% saturation (kPa)
- `n`: Hill coefficient (cooperativity factor)

### Predicted Curves
Patient-specific curves are calculated as:
```
predicted_p50 = reference_p50 + patient_shift
```

The Hill equation is then applied with the predicted p50 to generate the patient's expected ODC.

## Output

Exported files are saved as `patient_data_annotated_YYYYMMDD_HHMMSS.csv` with an additional `included` column (True/False) indicating annotation status.

## Dependencies

- dash==2.14.2
- plotly==5.18.0
- pandas==2.1.4
- numpy==1.26.2
- scipy==1.11.4

## License

MIT License