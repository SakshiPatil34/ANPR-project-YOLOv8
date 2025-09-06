#!/usr/bin/env python3
"""
License Plate Performance Calculator
Simplified version that handles the specific CSV format
"""

import csv
import json
from datetime import datetime

def load_csv_data(filename):
    """Load CSV data handling the pipe-separated format"""
    data = []
    headers = []
    
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            content = file.read().strip()
            lines = content.split('\n')
            
            for i, line in enumerate(lines):
                if '|' in line:
                    # Split by pipe and take the second part (after line number)
                    parts = line.split('|', 1)
                    if len(parts) > 1:
                        clean_line = parts[1].strip()
                        
                        if i == 0:  # Header line
                            headers = [h.strip() for h in clean_line.split(',')]
                        else:  # Data lines
                            values = [v.strip() for v in clean_line.split(',')]
                            if len(values) >= len(headers):
                                row_dict = dict(zip(headers, values))
                                data.append(row_dict)
        
        return data, headers
    except Exception as e:
        print(f"Error loading {filename}: {e}")
        return [], []

def safe_float(value):
    """Safely convert string to float"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0

def safe_int(value):
    """Safely convert string to int"""
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0

def calculate_performance_metrics(filename='test_interpolated.csv'):
    """Calculate comprehensive performance metrics"""
    
    print(f"Loading data from {filename}...")
    data, headers = load_csv_data(filename)
    
    if not data:
        print("No data loaded!")
        return None
    
    print(f"Loaded {len(data)} records")
    print(f"Headers: {headers}")
    
    # Initialize counters
    total_frames = len(data)
    detection_threshold = 0.5
    recognition_threshold = 0.3
    
    # Counters for different metrics
    perfect_detections = 0
    attempted_detections = 0
    perfect_recognitions = 0
    attempted_recognitions = 0
    valid_recognitions = 0
    perfect_combined = 0
    
    # Vehicle-specific tracking
    vehicle_stats = {}
    
    # Process each frame
    for row in data:
        # Get values safely
        detection_score = safe_float(row.get('license_plate_bbox_score', 0))
        recognition_score = safe_float(row.get('license_number_score', 0))
        license_text = row.get('license_number', '').strip()
        car_id = safe_int(row.get('car_id', 0))
        
        # Initialize vehicle stats if needed
        if car_id not in vehicle_stats:
            vehicle_stats[car_id] = {
                'frames': 0,
                'detections': 0,
                'recognitions': 0,
                'detection_scores': [],
                'recognition_scores': []
            }
        
        vehicle_stats[car_id]['frames'] += 1
        
        # Detection analysis
        if detection_score > 0:
            attempted_detections += 1
            vehicle_stats[car_id]['detection_scores'].append(detection_score)
            
            if detection_score > detection_threshold:
                perfect_detections += 1
                vehicle_stats[car_id]['detections'] += 1
        
        # Recognition analysis
        if recognition_score > 0:
            attempted_recognitions += 1
            vehicle_stats[car_id]['recognition_scores'].append(recognition_score)
            
            # Check if license text is valid
            is_valid_text = (license_text and 
                           license_text != '0' and 
                           len(license_text) >= 5)
            
            if recognition_score > recognition_threshold and is_valid_text:
                valid_recognitions += 1
                vehicle_stats[car_id]['recognitions'] += 1
                
                if recognition_score > 0.5:
                    perfect_recognitions += 1
        
        # Combined performance (both detection and recognition successful)
        if (detection_score > detection_threshold and 
            recognition_score > recognition_threshold and
            license_text and license_text != '0' and len(license_text) >= 5):
            perfect_combined += 1
    
    # Calculate vehicle-specific metrics
    processed_vehicle_stats = {}
    unique_vehicles = 0
    
    for car_id, stats in vehicle_stats.items():
        if stats['frames'] > 0:
            unique_vehicles += 1
            avg_det_score = sum(stats['detection_scores']) / len(stats['detection_scores']) if stats['detection_scores'] else 0
            avg_rec_score = sum(stats['recognition_scores']) / len(stats['recognition_scores']) if stats['recognition_scores'] else 0
            
            processed_vehicle_stats[f'car_{car_id}'] = {
                'total_frames': stats['frames'],
                'detection_rate': (stats['detections'] / stats['frames']) * 100,
                'recognition_rate': (stats['recognitions'] / stats['frames']) * 100,
                'avg_detection_confidence': avg_det_score,
                'avg_recognition_confidence': avg_rec_score
            }
    
    # Compile results
    results = {
        'analysis_timestamp': datetime.now().isoformat(),
        'dataset_info': {
            'total_frames': total_frames,
            'unique_vehicles': unique_vehicles,
            'detection_threshold': detection_threshold,
            'recognition_threshold': recognition_threshold
        },
        'detection_performance': {
            'total_frames': total_frames,
            'perfect_detections': perfect_detections,
            'attempted_detections': attempted_detections,
            'perfect_detection_rate': (perfect_detections / total_frames) * 100,
            'detection_attempt_rate': (attempted_detections / total_frames) * 100
        },
        'recognition_performance': {
            'total_frames': total_frames,
            'perfect_recognitions': perfect_recognitions,
            'valid_recognitions': valid_recognitions,
            'attempted_recognitions': attempted_recognitions,
            'perfect_recognition_rate': (perfect_recognitions / total_frames) * 100,
            'recognition_success_rate': (valid_recognitions / total_frames) * 100,
            'recognition_attempt_rate': (attempted_recognitions / total_frames) * 100
        },
        'combined_performance': {
            'total_frames': total_frames,
            'perfect_combined': perfect_combined,
            'perfect_combined_rate': (perfect_combined / total_frames) * 100
        },
        'vehicle_performance': processed_vehicle_stats
    }
    
    return results

def save_results(results, filename_prefix='performance_metrics'):
    """Save results to JSON and text files"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save JSON
    json_filename = f'{filename_prefix}_{timestamp}.json'
    with open(json_filename, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Save text report
    txt_filename = f'{filename_prefix}_{timestamp}.txt'
    with open(txt_filename, 'w') as f:
        f.write("LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE REPORT\n")
        f.write("=" * 65 + "\n\n")
        
        f.write(f"Analysis Date: {results['analysis_timestamp']}\n")
        f.write(f"Dataset: {results['dataset_info']['total_frames']} frames, {results['dataset_info']['unique_vehicles']} vehicles\n")
        f.write(f"Detection Threshold: {results['dataset_info']['detection_threshold']}\n")
        f.write(f"Recognition Threshold: {results['dataset_info']['recognition_threshold']}\n\n")
        
        # Detection metrics
        det = results['detection_performance']
        f.write("DETECTION PERFORMANCE\n")
        f.write("-" * 20 + "\n")
        f.write(f"Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%\n")
        f.write(f"Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Detections: {det['perfect_detections']}/{det['total_frames']}\n")
        f.write(f"Attempted Detections: {det['attempted_detections']}/{det['total_frames']}\n\n")
        
        # Recognition metrics
        rec = results['recognition_performance']
        f.write("RECOGNITION PERFORMANCE\n")
        f.write("-" * 22 + "\n")
        f.write(f"Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%\n")
        f.write(f"Recognition Success Rate: {rec['recognition_success_rate']:.2f}%\n")
        f.write(f"Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Recognitions: {rec['perfect_recognitions']}/{rec['total_frames']}\n")
        f.write(f"Valid Recognitions: {rec['valid_recognitions']}/{rec['total_frames']}\n")
        f.write(f"Attempted Recognitions: {rec['attempted_recognitions']}/{rec['total_frames']}\n\n")
        
        # Combined metrics
        comb = results['combined_performance']
        f.write("COMBINED PERFORMANCE (End-to-End)\n")
        f.write("-" * 35 + "\n")
        f.write(f"Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%\n")
        f.write(f"Perfect Combined: {comb['perfect_combined']}/{comb['total_frames']}\n\n")
        
        # Vehicle performance
        f.write("INDIVIDUAL VEHICLE PERFORMANCE\n")
        f.write("-" * 32 + "\n")
        for vehicle, stats in results['vehicle_performance'].items():
            f.write(f"{vehicle.upper()}:\n")
            f.write(f"  Total Frames: {stats['total_frames']}\n")
            f.write(f"  Detection Rate: {stats['detection_rate']:.2f}%\n")
            f.write(f"  Recognition Rate: {stats['recognition_rate']:.2f}%\n")
            f.write(f"  Avg Detection Confidence: {stats['avg_detection_confidence']:.4f}\n")
            f.write(f"  Avg Recognition Confidence: {stats['avg_recognition_confidence']:.4f}\n\n")
    
    print(f"\nResults saved to:")
    print(f"  📄 {json_filename}")
    print(f"  📄 {txt_filename}")

def main():
    """Main function to run the analysis"""
    
    # Try to find the best available file
    files_to_try = ['test_interpolated.csv', 'test.csv']
    
    results = None
    for filename in files_to_try:
        try:
            with open(filename, 'r'):
                print(f"Found {filename}")
                results = calculate_performance_metrics(filename)
                break
        except FileNotFoundError:
            continue
    
    if not results:
        print("❌ No test files found! Please ensure test.csv or test_interpolated.csv exists.")
        return
    
    # Print summary
    print("\n" + "="*70)
    print("📊 PERFORMANCE SUMMARY")
    print("="*70)
    
    det = results['detection_performance']
    rec = results['recognition_performance']
    comb = results['combined_performance']
    info = results['dataset_info']
    
    print(f"📋 Dataset: {info['total_frames']} frames from {info['unique_vehicles']} vehicles")
    print()
    print("🎯 DETECTION METRICS:")
    print(f"   • Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%")
    print(f"   • Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%")
    print(f"   • Perfect Detections: {det['perfect_detections']}/{det['total_frames']}")
    print()
    print("🔍 RECOGNITION METRICS:")
    print(f"   • Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%")
    print(f"   • Recognition Success Rate: {rec['recognition_success_rate']:.2f}%")
    print(f"   • Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%")
    print(f"   • Perfect Recognitions: {rec['perfect_recognitions']}/{rec['total_frames']}")
    print()
    print("🏆 OVERALL PERFORMANCE:")
    print(f"   • Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%")
    print(f"   • Perfect Combined Results: {comb['perfect_combined']}/{comb['total_frames']}")
    print()
    
    # Show top performing vehicles
    vehicle_perf = results['vehicle_performance']
    if vehicle_perf:
        print("🚗 TOP PERFORMING VEHICLES:")
        sorted_vehicles = sorted(vehicle_perf.items(), 
                               key=lambda x: x[1]['recognition_rate'], reverse=True)[:5]
        
        for vehicle, stats in sorted_vehicles:
            print(f"   • {vehicle}: {stats['recognition_rate']:.1f}% recognition rate "
                  f"({stats['total_frames']} frames)")
        print()
    
    # Save results
    save_results(results)
    print("✅ Analysis complete!")

if __name__ == "__main__":
    main()
