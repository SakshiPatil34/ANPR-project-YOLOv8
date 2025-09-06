#!/usr/bin/env python3
"""
License Plate Performance Metrics Calculator
Final version with robust CSV parsing
"""

import json
from datetime import datetime

def parse_csv_line(line):
    """Parse a line from the pipe-separated CSV format"""
    if '|' in line:
        parts = line.strip().split('|', 1)
        if len(parts) > 1:
            return parts[1].strip()
    return None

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

def load_csv_data(filename):
    """Load CSV data from the pipe-separated format"""
    data = []
    headers = []
    
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            lines = file.readlines()
        
        for i, line in enumerate(lines):
            clean_line = parse_csv_line(line)
            if clean_line:
                if i == 0:  # Header
                    headers = [h.strip() for h in clean_line.split(',')]
                else:  # Data
                    values = [v.strip() for v in clean_line.split(',')]
                    if len(values) >= len(headers):
                        row = {}
                        for j, header in enumerate(headers):
                            row[header] = values[j] if j < len(values) else ''
                        data.append(row)
        
        return data, headers
    except Exception as e:
        print(f"Error loading {filename}: {e}")
        return [], []

def calculate_metrics(filename):
    """Calculate comprehensive performance metrics"""
    
    print(f"🔍 Loading data from {filename}...")
    data, headers = load_csv_data(filename)
    
    if not data:
        print("❌ No data loaded!")
        return None
    
    print(f"✅ Loaded {len(data)} records")
    
    # Thresholds
    detection_threshold = 0.5
    recognition_threshold = 0.3
    
    # Initialize counters
    total_frames = len(data)
    perfect_detections = 0
    attempted_detections = 0
    perfect_recognitions = 0
    valid_recognitions = 0  
    attempted_recognitions = 0
    perfect_combined = 0
    
    # Vehicle tracking
    vehicle_stats = {}
    
    # Process each record
    for row in data:
        detection_score = safe_float(row.get('license_plate_bbox_score', 0))
        recognition_score = safe_float(row.get('license_number_score', 0))
        license_text = row.get('license_number', '').strip()
        car_id = safe_int(row.get('car_id', 0))
        
        # Initialize vehicle tracking
        if car_id not in vehicle_stats:
            vehicle_stats[car_id] = {
                'frames': 0,
                'perfect_detections': 0,
                'valid_recognitions': 0,
                'detection_scores': [],
                'recognition_scores': []
            }
        
        vehicle_stats[car_id]['frames'] += 1
        
        # Detection analysis
        has_detection_attempt = detection_score > 0
        has_perfect_detection = detection_score > detection_threshold
        
        if has_detection_attempt:
            attempted_detections += 1
            vehicle_stats[car_id]['detection_scores'].append(detection_score)
            
            if has_perfect_detection:
                perfect_detections += 1
                vehicle_stats[car_id]['perfect_detections'] += 1
        
        # Recognition analysis
        has_recognition_attempt = recognition_score > 0
        has_valid_text = (license_text and license_text != '0' and len(license_text) >= 5)
        has_valid_recognition = (recognition_score > recognition_threshold and has_valid_text)
        has_perfect_recognition = (recognition_score > 0.5 and has_valid_text)
        
        if has_recognition_attempt:
            attempted_recognitions += 1
            vehicle_stats[car_id]['recognition_scores'].append(recognition_score)
            
            if has_valid_recognition:
                valid_recognitions += 1
                vehicle_stats[car_id]['valid_recognitions'] += 1
                
                if has_perfect_recognition:
                    perfect_recognitions += 1
        
        # Combined performance
        if has_perfect_detection and has_valid_recognition:
            perfect_combined += 1
    
    # Calculate per-vehicle metrics
    processed_vehicles = {}
    unique_vehicles = 0
    
    for car_id, stats in vehicle_stats.items():
        if stats['frames'] > 0:
            unique_vehicles += 1
            
            avg_detection = sum(stats['detection_scores']) / len(stats['detection_scores']) if stats['detection_scores'] else 0
            avg_recognition = sum(stats['recognition_scores']) / len(stats['recognition_scores']) if stats['recognition_scores'] else 0
            
            processed_vehicles[f'car_{car_id}'] = {
                'total_frames': stats['frames'],
                'detection_rate': (stats['perfect_detections'] / stats['frames']) * 100,
                'recognition_rate': (stats['valid_recognitions'] / stats['frames']) * 100,
                'avg_detection_confidence': avg_detection,
                'avg_recognition_confidence': avg_recognition
            }
    
    # Overall averages
    all_detection_scores = []
    all_recognition_scores = []
    
    for row in data:
        det_score = safe_float(row.get('license_plate_bbox_score', 0))
        rec_score = safe_float(row.get('license_number_score', 0))
        if det_score > 0:
            all_detection_scores.append(det_score)
        if rec_score > 0:
            all_recognition_scores.append(rec_score)
    
    avg_detection_confidence = sum(all_detection_scores) / len(all_detection_scores) if all_detection_scores else 0
    avg_recognition_confidence = sum(all_recognition_scores) / len(all_recognition_scores) if all_recognition_scores else 0
    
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
            'perfect_detection_rate': (perfect_detections / total_frames) * 100,
            'detection_attempt_rate': (attempted_detections / total_frames) * 100,
            'perfect_detections': perfect_detections,
            'attempted_detections': attempted_detections,
            'avg_detection_confidence': avg_detection_confidence
        },
        'recognition_performance': {
            'perfect_recognition_rate': (perfect_recognitions / total_frames) * 100,
            'recognition_success_rate': (valid_recognitions / total_frames) * 100,
            'recognition_attempt_rate': (attempted_recognitions / total_frames) * 100,
            'perfect_recognitions': perfect_recognitions,
            'valid_recognitions': valid_recognitions,
            'attempted_recognitions': attempted_recognitions,
            'avg_recognition_confidence': avg_recognition_confidence
        },
        'combined_performance': {
            'perfect_combined_rate': (perfect_combined / total_frames) * 100,
            'perfect_combined': perfect_combined
        },
        'vehicle_performance': processed_vehicles
    }
    
    return results

def save_results(results, prefix='performance_metrics'):
    """Save results to JSON and text files"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # JSON file
    json_file = f'{prefix}_{timestamp}.json'
    with open(json_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Text report
    txt_file = f'{prefix}_{timestamp}.txt'
    with open(txt_file, 'w') as f:
        f.write("LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE ANALYSIS\n")
        f.write("=" * 70 + "\n\n")
        
        # Header info
        info = results['dataset_info']
        f.write(f"Analysis Date: {results['analysis_timestamp']}\n")
        f.write(f"Total Frames: {info['total_frames']}\n")
        f.write(f"Unique Vehicles: {info['unique_vehicles']}\n")
        f.write(f"Detection Threshold: {info['detection_threshold']}\n")
        f.write(f"Recognition Threshold: {info['recognition_threshold']}\n\n")
        
        # Detection metrics
        det = results['detection_performance']
        f.write("DETECTION PERFORMANCE\n")
        f.write("-" * 25 + "\n")
        f.write(f"Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%\n")
        f.write(f"Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Detections: {det['perfect_detections']}/{info['total_frames']}\n")
        f.write(f"Detection Attempts: {det['attempted_detections']}/{info['total_frames']}\n")
        f.write(f"Average Detection Confidence: {det['avg_detection_confidence']:.4f}\n\n")
        
        # Recognition metrics
        rec = results['recognition_performance']
        f.write("RECOGNITION PERFORMANCE\n")
        f.write("-" * 25 + "\n")
        f.write(f"Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%\n")
        f.write(f"Recognition Success Rate: {rec['recognition_success_rate']:.2f}%\n")
        f.write(f"Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Recognitions: {rec['perfect_recognitions']}/{info['total_frames']}\n")
        f.write(f"Valid Recognitions: {rec['valid_recognitions']}/{info['total_frames']}\n")
        f.write(f"Recognition Attempts: {rec['attempted_recognitions']}/{info['total_frames']}\n")
        f.write(f"Average Recognition Confidence: {rec['avg_recognition_confidence']:.4f}\n\n")
        
        # Combined performance
        comb = results['combined_performance']
        f.write("COMBINED PERFORMANCE (End-to-End)\n")
        f.write("-" * 35 + "\n")
        f.write(f"Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%\n")
        f.write(f"Perfect Combined Results: {comb['perfect_combined']}/{info['total_frames']}\n\n")
        
        # Vehicle breakdown
        f.write("INDIVIDUAL VEHICLE PERFORMANCE\n")
        f.write("-" * 35 + "\n")
        vehicles = results['vehicle_performance']
        for vehicle, stats in sorted(vehicles.items()):
            f.write(f"{vehicle.upper()}:\n")
            f.write(f"  Total Frames: {stats['total_frames']}\n")
            f.write(f"  Detection Rate: {stats['detection_rate']:.2f}%\n")
            f.write(f"  Recognition Rate: {stats['recognition_rate']:.2f}%\n")
            f.write(f"  Avg Detection Confidence: {stats['avg_detection_confidence']:.4f}\n")
            f.write(f"  Avg Recognition Confidence: {stats['avg_recognition_confidence']:.4f}\n\n")
    
    return json_file, txt_file

def main():
    """Main execution function"""
    
    # Try to find available files
    test_files = ['test_interpolated.csv', 'test.csv']
    
    results = None
    used_file = None
    
    for filename in test_files:
        try:
            with open(filename, 'r'):
                used_file = filename
                results = calculate_metrics(filename)
                break
        except FileNotFoundError:
            continue
    
    if not results:
        print("❌ No test files found!")
        return
    
    # Display summary
    print("\n" + "=" * 70)
    print("📊 LICENSE PLATE PERFORMANCE ANALYSIS RESULTS")
    print("=" * 70)
    
    info = results['dataset_info']
    det = results['detection_performance']
    rec = results['recognition_performance']
    comb = results['combined_performance']
    
    print(f"📁 Source: {used_file}")
    print(f"📋 Dataset: {info['total_frames']} frames from {info['unique_vehicles']} vehicles")
    print()
    
    print("🎯 DETECTION PERFORMANCE:")
    print(f"   • Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%")
    print(f"   • Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%")
    print(f"   • Perfect Detections: {det['perfect_detections']:,}/{info['total_frames']:,}")
    print(f"   • Average Confidence: {det['avg_detection_confidence']:.3f}")
    print()
    
    print("🔤 RECOGNITION PERFORMANCE:")
    print(f"   • Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%")
    print(f"   • Recognition Success Rate: {rec['recognition_success_rate']:.2f}%")
    print(f"   • Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%")
    print(f"   • Perfect Recognitions: {rec['perfect_recognitions']:,}/{info['total_frames']:,}")
    print(f"   • Valid Recognitions: {rec['valid_recognitions']:,}/{info['total_frames']:,}")
    print(f"   • Average Confidence: {rec['avg_recognition_confidence']:.3f}")
    print()
    
    print("🏆 COMBINED PERFORMANCE:")
    print(f"   • Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%")
    print(f"   • Perfect Combined Results: {comb['perfect_combined']:,}/{info['total_frames']:,}")
    print()
    
    # Top performing vehicles
    vehicles = results['vehicle_performance']
    if vehicles:
        print("🚗 TOP PERFORMING VEHICLES (by recognition rate):")
        sorted_vehicles = sorted(vehicles.items(), 
                               key=lambda x: x[1]['recognition_rate'], 
                               reverse=True)[:5]
        
        for vehicle, stats in sorted_vehicles:
            print(f"   • {vehicle}: {stats['recognition_rate']:.1f}% recognition "
                  f"({stats['total_frames']} frames)")
        print()
    
    # Save results
    json_file, txt_file = save_results(results)
    
    print("💾 SAVED RESULTS:")
    print(f"   📄 {json_file}")
    print(f"   📄 {txt_file}")
    print()
    print("✅ Analysis complete!")

if __name__ == "__main__":
    main()
