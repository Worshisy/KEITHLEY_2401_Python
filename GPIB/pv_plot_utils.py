import matplotlib.pyplot as plt
import numpy as np
import datetime
import matplotlib.ticker as mticker

def format_si_number(value, unit=''):
    """
    Format a number with SI prefixes (m, μ, n, p) and 2 significant figures.
    
    Parameters:
    -----------
    value : float
        The value to format
    unit : str
        The unit to append
        
    Returns:
    --------
    str : Formatted string with SI prefix
    """
    if value == 0:
        return f"0 {unit}"
    
    # Determine the appropriate prefix
    abs_val = abs(value)
    if abs_val >= 1:
        prefix = ''
        factor = 1
    elif abs_val >= 1e-3:
        prefix = 'm'
        factor = 1e3
    elif abs_val >= 1e-6:
        prefix = 'μ'
        factor = 1e6
    elif abs_val >= 1e-9:
        prefix = 'n'
        factor = 1e9
    elif abs_val >= 1e-12:
        prefix = 'p'
        factor = 1e12
    else:
        prefix = 'f'
        factor = 1e15
    
    # Format to 2 significant figures
    scaled_value = value * factor
    if abs(scaled_value) >= 10:
        formatted = f"{scaled_value:.1f}"
    else:
        formatted = f"{scaled_value:.2f}"
    
    return f"{formatted} {prefix}{unit}"

def plot_pv_iv_curve(voltage_values, measured_currents, save_name, show_plot=True):
    """
    Plot I-V curve for PV analysis with proper fill factor calculation.
    
    Parameters:
    -----------
    voltage_values : array-like
        Array of voltage values
    measured_currents : array-like
        Array of current values
    save_name : str
        Base name for saving the plot
    show_plot : bool
        Whether to display the plot (default: True)
    
    Returns:
    --------
    dict : Dictionary containing PV parameters (isc, voc, v_mpp, i_mpp, p_mpp, fill_factor)
    """
    # Convert to numpy arrays
    voltage_values = np.array(voltage_values)
    measured_currents = np.array(measured_currents)
    
    # Create the plot
    plt.figure(figsize=(7, 5))
    plt.plot(voltage_values, measured_currents, 'o-', label='PV I-V')
    
    # Find and mark current at zero voltage
    zero_voltage_idx = np.argmin(np.abs(voltage_values))
    zero_voltage_current = measured_currents[zero_voltage_idx]
    plt.plot(voltage_values[zero_voltage_idx], zero_voltage_current, 'ro', markersize=10, 
             label=f'I_sc : {format_si_number(zero_voltage_current, "A")}')
    
    # Find and mark voltage at zero current (closest to zero)
    zero_current_idx = np.argmin(np.abs(measured_currents))
    zero_current_voltage = voltage_values[zero_current_idx]
    plt.plot(zero_current_voltage, measured_currents[zero_current_idx], 'go', markersize=10, 
             label=f'V_oc: {format_si_number(zero_current_voltage, "V")}')
    
    # For PV analysis, only consider the region where I < 0 and V > 0
    # This is the power generation region of the PV cell
    valid_pv_mask = (measured_currents < 0) & (voltage_values > 0)
    
    if np.any(valid_pv_mask):
        # Filter data for valid PV region
        valid_voltages = voltage_values[valid_pv_mask]
        valid_currents = measured_currents[valid_pv_mask]
        
        # Calculate power in the valid region (power = -voltage * current for positive power)
        power = -valid_voltages * valid_currents
        mpp_idx = np.argmax(power)
        v_mpp = valid_voltages[mpp_idx]
        i_mpp = valid_currents[mpp_idx]
        p_mpp = power[mpp_idx]
        
        # Find Isc and Voc in the valid region
        # Isc: current at minimum voltage in valid region
        # Voc: voltage at current closest to zero in valid region
        min_voltage_idx = np.argmin(valid_voltages)
        zero_current_valid_idx = np.argmin(np.abs(valid_currents))
        
        isc = valid_currents[min_voltage_idx]  # Should be negative
        voc = valid_voltages[zero_current_valid_idx]  # Should be positive
        
        # Calculate fill factor using absolute values
        fill_factor = abs(v_mpp * i_mpp) / (abs(voc) * abs(isc)) if (abs(voc) * abs(isc)) != 0 else 0
        
        # Mark MPP on the plot
        plt.plot(v_mpp, i_mpp, 'bs', markersize=10, label=f'MPP: {format_si_number(p_mpp, "W")}')
        
        # Draw fill factor visualization lines
        # Horizontal line from x=0 (y-axis) to MPP
        plt.plot([0, v_mpp], [i_mpp, i_mpp], color='red', linestyle='--', alpha=0.7, linewidth=1)
        
        # Vertical line from y=0 (x-axis) to MPP
        plt.plot([v_mpp, v_mpp], [0, i_mpp], color='red', linestyle='--', alpha=0.7, linewidth=1)
        
        # Mark y=0 line darker (x-axis)
        plt.axhline(y=0, color='black', linestyle='-', alpha=0.8, linewidth=2)
        
        # Mark x=0 line darker (y-axis)
        plt.axvline(x=0, color='black', linestyle='-', alpha=0.8, linewidth=2)
        
        # Annotate fill factor
        plt.annotate(f'    FF = {fill_factor:.2f}', xy=(v_mpp, i_mpp), xytext=(v_mpp, i_mpp*1.1),
                    arrowprops=dict(facecolor='black', shrink=0.05), fontsize=12, color='blue')
        
        print(f"PV Analysis Results:")
        print(f"Isc = {format_si_number(isc, 'A')}")
        print(f"Voc = {format_si_number(voc, 'V')}")
        print(f"MPP: V = {format_si_number(v_mpp, 'V')}, I = {format_si_number(i_mpp, 'A')}, P = {format_si_number(p_mpp, 'W')}")
        print(f"Fill Factor = {fill_factor:.3f}")
        
        pv_params = {
            'isc': isc,
            'voc': voc,
            'v_mpp': v_mpp,
            'i_mpp': i_mpp,
            'p_mpp': p_mpp,
            'fill_factor': fill_factor,
            'valid_pv_region': True
        }
        
    else:
        print("No valid PV region found (I < 0 and V > 0)")
        # Fallback to original calculation if no valid region
        power = voltage_values * measured_currents
        mpp_idx = np.argmax(power)
        v_mpp = voltage_values[mpp_idx]
        i_mpp = measured_currents[mpp_idx]
        p_mpp = power[mpp_idx]
        
        isc = measured_currents[zero_voltage_idx]
        voc = voltage_values[zero_current_idx]
        fill_factor = (v_mpp * i_mpp) / (voc * isc) if (voc * isc) != 0 else 0
        
        plt.plot(v_mpp, i_mpp, 'bs', markersize=10, label=f'MPP: {format_si_number(p_mpp, "W")}')
        
        # Draw fill factor visualization lines for fallback case
        # Horizontal line from x=0 (y-axis) to MPP
        plt.plot([0, v_mpp], [i_mpp, i_mpp], color='red', linestyle='--', alpha=0.7, linewidth=1)
        
        # Vertical line from y=0 (x-axis) to MPP
        plt.plot([v_mpp, v_mpp], [0, i_mpp], color='red', linestyle='--', alpha=0.7, linewidth=1)
        
        # Mark y=0 line darker (x-axis)
        plt.axhline(y=0, color='black', linestyle='-', alpha=0.8, linewidth=2)
        
        # Mark x=0 line darker (y-axis)
        plt.axvline(x=0, color='black', linestyle='-', alpha=0.8, linewidth=2)
        
        plt.annotate(f'    FF = {fill_factor:.2f}', xy=(v_mpp, i_mpp), xytext=(v_mpp, i_mpp*1.1),
                    arrowprops=dict(facecolor='black', shrink=0.05), fontsize=12, color='blue')
        
        pv_params = {
            'isc': isc,
            'voc': voc,
            'v_mpp': v_mpp,
            'i_mpp': i_mpp,
            'p_mpp': p_mpp,
            'fill_factor': fill_factor,
            'valid_pv_region': False
        }
    
    # Format the plot
    plt.xlabel('Voltage (V)')
    plt.ylabel('Current (A)')
    plt.title(save_name)
    plt.grid(True)
    plt.legend(loc='upper left')
    
    # Format y-axis ticks with SI prefixes
    def si_tick_formatter(y, pos):
        return format_si_number(y, 'A')
    plt.gca().yaxis.set_major_formatter(mticker.FuncFormatter(si_tick_formatter))

    # Adjust y-axis so positive range is no larger than negative range
    ax = plt.gca()
    y_min, y_max = ax.get_ylim()
    all_currents = measured_currents
    neg_min = np.min(all_currents)
    pos_max = np.max(all_currents)
    # Only adjust if there are both positive and negative values
    if neg_min < 0 and pos_max > 0:
        max_abs_neg = abs(neg_min)
        new_pos_max = min(pos_max, max_abs_neg)
        ax.set_ylim(neg_min, new_pos_max)

    # Create date subfolder and save the plot
    date_folder = datetime.datetime.now().strftime("%Y%m%d")
    import os
    os.makedirs(f"./data/{date_folder}", exist_ok=True)
    time_stamp = datetime.datetime.now().strftime("%y%m%d_%H%M%S")
    plt.savefig(f"./data/{date_folder}/{save_name}_diode_iv_plot_{time_stamp}.png", dpi=300)
    plt.savefig(f"./data/{date_folder}/{save_name}_diode_iv_plot_{time_stamp}.svg", dpi=300)
    
    if show_plot:
        plt.show()
    
    return pv_params

def plot_multiple_pv_files(series_name, pv_area=1.0, data_dir="./data/", date=None):
    """
    Plot multiple PV files and normalize by area.
    
    Parameters:
    -----------
    series_name : str
        Base name for the series (e.g., 'midPV', 'smallPV')
    pv_area : float
        PV area in mm^2 for current normalization
    data_dir : str
        Directory containing the data files
    date : str or None
        Date string in 'YYYYMMDD' format to specify subfolder. If None, search all.
    """
    import os
    import glob
    import pandas as pd

    # If date is provided, look in the subfolder
    if date is not None:
        search_dir = os.path.join(data_dir, date)
    else:
        search_dir = data_dir

    # Find all CSV files starting with the series name
    csv_files = glob.glob(os.path.join(search_dir, f"{series_name}*.csv"))

    if not csv_files:
        print(f"No CSV files found for series '{series_name}' in {search_dir}")
        return

    # Plot all files
    plt.figure(figsize=(9, 6))
    
    # Loop through each CSV file and plot its data
    for file in csv_files:
        df = pd.read_csv(file)
        voltage_values = df["Voltage (V)"].values
        measured_currents = df["Current (A)"].values
        
        # Use filename as legend label
        label = os.path.basename(file).replace(".csv", "").replace("diode_iv_data_25", "")
        plt.plot(measured_currents/pv_area, -voltage_values, 'o-', label=label)
        
        # Calculate MPP for this file
        power = (measured_currents/pv_area) * (-voltage_values)
        mpp = np.max(power)
        print(f"{label}: MPP = {mpp*1e6:.2f} μW/mm²")
    
    # Formatting
    plt.ylabel('Voltage (V)')
    plt.xlabel('Current Density (A/mm²)')
    plt.xscale('log')  # Set x-axis to log scale
    plt.title(f'{series_name} I-V Sweep (Normalized by Area)')
    plt.grid(True)
    plt.legend()
    
    # Create date subfolder and save the plot
    date_folder = datetime.datetime.now().strftime("%Y%m%d")
    os.makedirs(f"./data/{date_folder}", exist_ok=True)
    plt.savefig(f"./data/{date_folder}/{series_name} I-V Sweep (Normalized).png", dpi=300, bbox_inches="tight")
    plt.show()

def plot_multiple_pv_iv_curves(series_name, data_dir="./data/", date=None):
    """
    Overlay all I-V curves from a group of CSV files (with the same date/series_name logic as plot_multiple_pv_files)
    on a single figure, using the same style and analysis as plot_pv_iv_curve.
    Each curve will have its own color and label.
    The figure will be saved as PNG and SVG in the date subfolder.
    """
    import os
    import glob
    import pandas as pd
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    import numpy as np

    # If date is provided, look in the subfolder
    if date is not None:
        search_dir = os.path.join(data_dir, date)
    else:
        search_dir = data_dir

    csv_files = glob.glob(os.path.join(search_dir, f"{series_name}*.csv"))
    if not csv_files:
        print(f"No CSV files found for series '{series_name}' in {search_dir}")
        return

    plt.figure(figsize=(7, 5))
    ax = plt.gca()

    for file in csv_files:
        df = pd.read_csv(file)
        voltage_values = df["Voltage (V)"].values
        measured_currents = df["Current (A)"].values
        label = os.path.basename(file).replace(".csv", "").replace("diode_iv_data_25", "")

        # PV analysis logic (same as plot_pv_iv_curve)
        voltage_values = np.array(voltage_values)
        measured_currents = np.array(measured_currents)
        valid_pv_mask = (measured_currents < 0) & (voltage_values > 0)
        if np.any(valid_pv_mask):
            valid_voltages = voltage_values[valid_pv_mask]
            valid_currents = measured_currents[valid_pv_mask]
            power = -valid_voltages * valid_currents
            mpp_idx = np.argmax(power)
            v_mpp = valid_voltages[mpp_idx]
            i_mpp = valid_currents[mpp_idx]
            p_mpp = power[mpp_idx]
            min_voltage_idx = np.argmin(valid_voltages)
            zero_current_valid_idx = np.argmin(np.abs(valid_currents))
            isc = valid_currents[min_voltage_idx]
            voc = valid_voltages[zero_current_valid_idx]
            fill_factor = abs(v_mpp * i_mpp) / (abs(voc) * abs(isc)) if (abs(voc) * abs(isc)) != 0 else 0
        else:
            power = voltage_values * measured_currents
            mpp_idx = np.argmax(power)
            v_mpp = voltage_values[mpp_idx]
            i_mpp = measured_currents[mpp_idx]
            p_mpp = power[mpp_idx]
            zero_voltage_idx = np.argmin(np.abs(voltage_values))
            zero_current_idx = np.argmin(np.abs(measured_currents))
            isc = measured_currents[zero_voltage_idx]
            voc = voltage_values[zero_current_idx]
            fill_factor = (v_mpp * i_mpp) / (voc * isc) if (voc * isc) != 0 else 0

        # Print results for each file
        print(f"{label}:")
        print(f"  Isc = {format_si_number(isc, 'A')}")
        print(f"  Voc = {format_si_number(voc, 'V')}")
        print(f"  MPP: V = {format_si_number(v_mpp, 'V')}, I = {format_si_number(i_mpp, 'A')}, P = {format_si_number(p_mpp, 'W')}")
        print(f"  Fill Factor = {fill_factor:.3f}\n")

        # Plot the I-V curve
        legend_label = f"{label}: MPP={format_si_number(p_mpp, 'W')}, V={format_si_number(v_mpp, 'V')}, I={format_si_number(i_mpp, 'A')}, FF={fill_factor:.2f}"
        ax.plot(voltage_values, measured_currents, 'o-', label=legend_label)
        # Mark the MPP
        ax.plot(v_mpp, i_mpp, 'bs', markersize=8)

    # Format y-axis ticks with SI prefixes
    def si_tick_formatter(y, pos):
        return format_si_number(y, 'A')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(si_tick_formatter))

    plt.xlabel('Voltage (V)')
    plt.ylabel('Current (A)')
    plt.title(f'{series_name} I-V Curves Overlay')
    plt.grid(True)
    plt.legend(loc='upper left')

    # Adjust y-axis so positive range is no larger than negative range
    y_min, y_max = ax.get_ylim()
    # Find the largest negative and positive current values across all curves
    all_currents = []
    for file in csv_files:
        df = pd.read_csv(file)
        all_currents.extend(df["Current (A)"].values)
    all_currents = np.array(all_currents)
    neg_min = np.min(all_currents)
    pos_max = np.max(all_currents)
    # Only adjust if there are both positive and negative values
    if neg_min < 0 and pos_max > 0:
        max_abs_neg = abs(neg_min)
        new_pos_max = min(pos_max, max_abs_neg)
        ax.set_ylim(neg_min, new_pos_max)

    # Save the plot as PNG and SVG in the date subfolder
    date_folder = date if date is not None else datetime.datetime.now().strftime("%Y%m%d")
    os.makedirs(f"./data/{date_folder}", exist_ok=True)
    time_stamp = datetime.datetime.now().strftime("%y%m%d_%H%M%S")
    plt.savefig(f"./data/{date_folder}/{series_name}_IV_overlay_{time_stamp}.png", dpi=300)
    plt.savefig(f"./data/{date_folder}/{series_name}_IV_overlay_{time_stamp}.svg", dpi=300)
    plt.show()