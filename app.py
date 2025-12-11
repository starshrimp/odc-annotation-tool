"""
Neonatal Oxygen Dissociation Curve (ODC) Annotation Tool

A Dash-based application to visualize neonatal reference curves, patient datapoints,
and predicted curves using the Hill equation.
"""

import dash
from dash import dcc, html, Input, Output, State, callback_context
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from scipy.optimize import curve_fit
from datetime import datetime

# Initialize the Dash app
app = dash.Dash(__name__)
app.title = "Neonatal ODC Annotation Tool"

# Load data
try:
    reference_df = pd.read_csv('reference_curve.csv')
    patient_df = pd.read_csv('patient_data.csv')
    # Add included flag (default all included)
    if 'included' not in patient_df.columns:
        patient_df['included'] = True
except FileNotFoundError as e:
    print(f"Error loading data files: {e}")
    reference_df = pd.DataFrame({'PO2 (kPa)': [], 'SO2 (%)': []})
    patient_df = pd.DataFrame({
        'Anon.Patient_ID': [], 'PiO2(kPa)': [], 'SpO2(%)': [],
        'Hb': [], 'shift': [], 'shunt': [], 'included': []
    })

# Hill equation for oxygen dissociation curve
def hill_equation(PO2, p50, n, sat_max=100):
    """
    Hill equation for oxygen saturation.
    
    Parameters:
    - PO2: Partial pressure of oxygen (kPa)
    - p50: Partial pressure at 50% saturation (kPa)
    - n: Hill coefficient (cooperativity)
    - sat_max: Maximum saturation (default 100%)
    
    Returns:
    - SO2: Oxygen saturation (%)
    """
    return sat_max * (PO2**n) / (p50**n + PO2**n)

def fit_reference_curve(reference_df):
    """Fit Hill equation to reference curve data."""
    try:
        PO2 = reference_df['PO2 (kPa)'].values
        SO2 = reference_df['SO2 (%)'].values
        
        # Initial guess: p50 around 3-4 kPa, n around 2.7 (typical for hemoglobin)
        popt, _ = curve_fit(hill_equation, PO2, SO2, p0=[3.5, 2.7], maxfev=10000)
        return popt[0], popt[1]  # p50, n
    except Exception as e:
        print(f"Error fitting curve: {e}")
        return 3.5, 2.7  # Default values

# Fit reference curve to get p50 and Hill coefficient
reference_p50, hill_n = fit_reference_curve(reference_df)

def generate_predicted_curve(reference_p50, shift, hill_n, po2_range=None):
    """Generate predicted curve with patient-specific shift."""
    if po2_range is None:
        po2_range = np.linspace(0.5, 8, 100)
    
    predicted_p50 = reference_p50 + shift
    predicted_so2 = hill_equation(po2_range, predicted_p50, hill_n)
    
    return po2_range, predicted_so2

# App layout
app.layout = html.Div([
    html.Div([
        html.H1("Neonatal Oxygen Dissociation Curve Annotation Tool", 
                style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': 10}),
        html.P("Click on patient datapoints to include/exclude them from analysis",
               style={'textAlign': 'center', 'color': '#7f8c8d', 'marginBottom': 20}),
    ]),
    
    html.Div([
        html.Div([
            dcc.Graph(
                id='odc-graph',
                config={'displayModeBar': True, 'displaylogo': False},
                style={'height': '70vh'}
            ),
        ], style={'width': '100%'}),
        
        html.Div([
            html.Div([
                html.Button(
                    'Export Annotated Data',
                    id='export-button',
                    n_clicks=0,
                    style={
                        'backgroundColor': '#3498db',
                        'color': 'white',
                        'border': 'none',
                        'padding': '10px 20px',
                        'fontSize': '16px',
                        'borderRadius': '5px',
                        'cursor': 'pointer',
                        'marginRight': '10px'
                    }
                ),
                html.Button(
                    'Reset All',
                    id='reset-button',
                    n_clicks=0,
                    style={
                        'backgroundColor': '#e74c3c',
                        'color': 'white',
                        'border': 'none',
                        'padding': '10px 20px',
                        'fontSize': '16px',
                        'borderRadius': '5px',
                        'cursor': 'pointer'
                    }
                ),
            ], style={'display': 'flex', 'justifyContent': 'center', 'marginTop': 20}),
            
            html.Div(id='export-status', 
                    style={'textAlign': 'center', 'marginTop': 10, 'color': '#27ae60', 'fontWeight': 'bold'}),
            
            html.Div([
                html.H3("Statistics", style={'color': '#2c3e50'}),
                html.Div(id='stats-display', style={'fontSize': '14px'}),
            ], style={'marginTop': 20, 'padding': '20px', 'backgroundColor': '#ecf0f1', 'borderRadius': '5px'}),
        ], style={'padding': '0 20px'}),
    ]),
    
    # Store for patient data state
    dcc.Store(id='patient-data-store', data=patient_df.to_dict('records')),
])

@app.callback(
    [Output('odc-graph', 'figure'),
     Output('stats-display', 'children')],
    [Input('patient-data-store', 'data')]
)
def update_graph(patient_data_dict):
    """Update the graph with reference curve, patient data, and predicted curves."""
    
    # Convert stored data back to DataFrame
    current_patient_df = pd.DataFrame(patient_data_dict)
    
    # Create figure
    fig = go.Figure()
    
    # Add reference curve
    fig.add_trace(go.Scatter(
        x=reference_df['PO2 (kPa)'],
        y=reference_df['SO2 (%)'],
        mode='lines',
        name='Reference Curve',
        line=dict(color='black', width=3),
        hovertemplate='PO2: %{x:.2f} kPa<br>SO2: %{y:.2f}%<extra></extra>'
    ))
    
    # Add predicted curves for each patient (based on shift)
    if not current_patient_df.empty:
        unique_patients = current_patient_df['Anon.Patient_ID'].unique()
        colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c']
        
        for idx, patient_id in enumerate(unique_patients):
            patient_subset = current_patient_df[current_patient_df['Anon.Patient_ID'] == patient_id]
            shift = patient_subset['shift'].iloc[0]
            
            # Generate predicted curve
            po2_pred, so2_pred = generate_predicted_curve(reference_p50, shift, hill_n)
            
            color = colors[idx % len(colors)]
            
            # Add predicted curve
            fig.add_trace(go.Scatter(
                x=po2_pred,
                y=so2_pred,
                mode='lines',
                name=f'{patient_id} Predicted',
                line=dict(color=color, width=2, dash='dash'),
                hovertemplate='PO2: %{x:.2f} kPa<br>SO2: %{y:.2f}%<extra></extra>'
            ))
            
            # Add included datapoints
            included_data = patient_subset[patient_subset['included']]
            if not included_data.empty:
                fig.add_trace(go.Scatter(
                    x=included_data['PiO2(kPa)'],
                    y=included_data['SpO2(%)'],
                    mode='markers',
                    name=f'{patient_id} (Included)',
                    marker=dict(color=color, size=10, symbol='circle', 
                               line=dict(color='white', width=2)),
                    customdata=included_data.index,
                    hovertemplate='Patient: ' + patient_id + '<br>PO2: %{x:.2f} kPa<br>SO2: %{y:.2f}%<br>Hb: ' + 
                                 included_data['Hb'].astype(str) + '<br>Shift: ' + 
                                 included_data['shift'].astype(str) + '<br>Status: Included<extra></extra>'
                ))
            
            # Add excluded datapoints
            excluded_data = patient_subset[~patient_subset['included']]
            if not excluded_data.empty:
                fig.add_trace(go.Scatter(
                    x=excluded_data['PiO2(kPa)'],
                    y=excluded_data['SpO2(%)'],
                    mode='markers',
                    name=f'{patient_id} (Excluded)',
                    marker=dict(color=color, size=10, symbol='x', 
                               line=dict(width=2)),
                    customdata=excluded_data.index,
                    hovertemplate='Patient: ' + patient_id + '<br>PO2: %{x:.2f} kPa<br>SO2: %{y:.2f}%<br>Hb: ' + 
                                 excluded_data['Hb'].astype(str) + '<br>Shift: ' + 
                                 excluded_data['shift'].astype(str) + '<br>Status: Excluded<extra></extra>'
                ))
    
    # Update layout
    fig.update_layout(
        title='Oxygen Dissociation Curves',
        xaxis_title='PO2 (kPa)',
        yaxis_title='SO2 (%)',
        hovermode='closest',
        plot_bgcolor='white',
        xaxis=dict(gridcolor='lightgray', range=[0, 8]),
        yaxis=dict(gridcolor='lightgray', range=[0, 105]),
        legend=dict(x=0.02, y=0.98, bgcolor='rgba(255,255,255,0.8)'),
        font=dict(size=12)
    )
    
    # Calculate statistics
    total_points = len(current_patient_df)
    included_points = current_patient_df['included'].sum()
    excluded_points = total_points - included_points
    
    stats_text = [
        html.P(f"Total datapoints: {total_points}"),
        html.P(f"Included: {included_points}", style={'color': '#27ae60'}),
        html.P(f"Excluded: {excluded_points}", style={'color': '#e74c3c'}),
        html.P(f"Reference p50: {reference_p50:.3f} kPa"),
        html.P(f"Hill coefficient: {hill_n:.3f}"),
    ]
    
    return fig, stats_text

@app.callback(
    Output('patient-data-store', 'data'),
    [Input('odc-graph', 'clickData'),
     Input('reset-button', 'n_clicks')],
    [State('patient-data-store', 'data')],
    prevent_initial_call=True
)
def toggle_point(click_data, reset_clicks, patient_data_dict):
    """Toggle inclusion status of clicked points or reset all."""
    
    ctx = callback_context
    if not ctx.triggered:
        return patient_data_dict
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    current_patient_df = pd.DataFrame(patient_data_dict)
    
    if trigger_id == 'reset-button':
        # Reset all to included
        current_patient_df['included'] = True
        return current_patient_df.to_dict('records')
    
    if trigger_id == 'odc-graph' and click_data is not None:
        # Check if clicked point has customdata (patient datapoint)
        if 'points' in click_data and len(click_data['points']) > 0:
            point = click_data['points'][0]
            if 'customdata' in point:
                idx = point['customdata']
                if idx in current_patient_df.index:
                    # Toggle the included status
                    current_patient_df.at[idx, 'included'] = not current_patient_df.at[idx, 'included']
    
    return current_patient_df.to_dict('records')

@app.callback(
    Output('export-status', 'children'),
    Input('export-button', 'n_clicks'),
    State('patient-data-store', 'data'),
    prevent_initial_call=True
)
def export_data(n_clicks, patient_data_dict):
    """Export annotated data to CSV."""
    if n_clicks > 0:
        current_patient_df = pd.DataFrame(patient_data_dict)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'patient_data_annotated_{timestamp}.csv'
        current_patient_df.to_csv(filename, index=False)
        return f"Data exported to {filename}"
    return ""

if __name__ == '__main__':
    print(f"\nNeonatal ODC Annotation Tool")
    print(f"Reference p50: {reference_p50:.3f} kPa")
    print(f"Hill coefficient: {hill_n:.3f}")
    print(f"\nStarting application on http://127.0.0.1:8050")
    print("Click on patient datapoints to toggle inclusion/exclusion\n")
    # Debug mode is enabled for local development only
    # For production use, set debug=False and use appropriate hosting
    app.run_server(debug=True, host='127.0.0.1', port=8050)
