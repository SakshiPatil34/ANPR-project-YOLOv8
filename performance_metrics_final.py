#!/usr/bin/env python3
"""
License Plate Detection & Recognition Performance Metrics Calculator
Final working version
"""

import csv
import json
from datetime import datetime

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
    """Load CSV data"""
    data = []
    headers = []
    
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            headers = next(reader, [])
            
            for row in reader:
                if len(row) >= len(headers):
                    row_dict = {}
                    for i, header in enumerate(headers):
                        row_dict[header] = row[i] if i < len(row) else ''
                    data.append(row_dict)
        
        return data, headers
    except Exception as e:
        print(f"Error loading {filename}: {e}")
        return [], []

def calculate_performance_metrics(filename):
    """Calculate comprehensive performance metrics"""
    
    print(f"🔍 Loading data from {filename}...")
    data, headers = load_csv_data(filename)
    
    if not data:
        print("❌ No data loaded!")
        return None
    
    print(f"✅ Loaded {len(data)} records")
    print(f"📋 Headers: {headers}")
    
    # Configuration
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
        
        # Combined performance (both detection and recognition successful)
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
    
    # Calculate overall confidence averages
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
    
    # Compile final results
    results = {
        'analysis_timestamp': datetime.now().isoformat(),
        'dataset_info': {
            'source_file': filename,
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
            'avg_detection_confidence': avg_detection_confidence,
            'total_frames': total_frames
        },
        'recognition_performance': {
            'perfect_recognition_rate': (perfect_recognitions / total_frames) * 100,
            'recognition_success_rate': (valid_recognitions / total_frames) * 100,
            'recognition_attempt_rate': (attempted_recognitions / total_frames) * 100,
            'perfect_recognitions': perfect_recognitions,
            'valid_recognitions': valid_recognitions,
            'attempted_recognitions': attempted_recognitions,
            'avg_recognition_confidence': avg_recognition_confidence,
            'total_frames': total_frames
        },
        'combined_performance': {
            'perfect_combined_rate': (perfect_combined / total_frames) * 100,
            'perfect_combined': perfect_combined,
            'total_frames': total_frames
        },
        'vehicle_performance': processed_vehicles
    }
    
    return results

def save_results(results, prefix='performance_analysis'):
    """Save results to JSON and text files"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save JSON
    json_file = f'{prefix}_{timestamp}.json'
    with open(json_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Save detailed text report
    txt_file = f'{prefix}_{timestamp}.txt'
    with open(txt_file, 'w') as f:
        f.write("LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE ANALYSIS\n")
        f.write("=" * 70 + "\n\n")
        
        # Dataset info
        info = results['dataset_info']
        f.write(f"Analysis Date: {results['analysis_timestamp']}\n")
        f.write(f"Source File: {info['source_file']}\n")
        f.write(f"Total Frames Analyzed: {info['total_frames']:,}\n")
        f.write(f"Unique Vehicles: {info['unique_vehicles']}\n")
        f.write(f"Detection Threshold: {info['detection_threshold']}\n")
        f.write(f"Recognition Threshold: {info['recognition_threshold']}\n\n")
        
        # Detection performance
        det = results['detection_performance']
        f.write("DETECTION PERFORMANCE\n")
        f.write("-" * 30 + "\n")
        f.write(f"Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%\n")
        f.write(f"Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Detections: {det['perfect_detections']:,} / {det['total_frames']:,}\n")
        f.write(f"Detection Attempts: {det['attempted_detections']:,} / {det['total_frames']:,}\n")
        f.write(f"Average Detection Confidence: {det['avg_detection_confidence']:.4f}\n\n")
        
        # Recognition performance
        rec = results['recognition_performance']
        f.write("RECOGNITION PERFORMANCE\n")
        f.write("-" * 30 + "\n")
        f.write(f"Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%\n")
        f.write(f"Recognition Success Rate: {rec['recognition_success_rate']:.2f}%\n")
        f.write(f"Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%\n")
        f.write(f"Perfect Recognitions: {rec['perfect_recognitions']:,} / {rec['total_frames']:,}\n")
        f.write(f"Valid Recognitions: {rec['valid_recognitions']:,} / {rec['total_frames']:,}\n")
        f.write(f"Recognition Attempts: {rec['attempted_recognitions']:,} / {rec['total_frames']:,}\n")
        f.write(f"Average Recognition Confidence: {rec['avg_recognition_confidence']:.4f}\n\n")
        
        # Combined performance
        comb = results['combined_performance']
        f.write("COMBINED PERFORMANCE (End-to-End Success)\n")
        f.write("-" * 45 + "\n")
        f.write(f"Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%\n")
        f.write(f"Perfect Combined Results: {comb['perfect_combined']:,} / {comb['total_frames']:,}\n\n")
        
        # Individual vehicle performance
        f.write("INDIVIDUAL VEHICLE PERFORMANCE\n")
        f.write("-" * 40 + "\n")
        vehicles = results['vehicle_performance']
        for vehicle_id in sorted(vehicles.keys(), key=lambda x: int(x.split('_')[1])):
            stats = vehicles[vehicle_id]
            f.write(f"{vehicle_id.upper()}:\n")
            f.write(f"  Total Frames: {stats['total_frames']:,}\n")
            f.write(f"  Detection Rate: {stats['detection_rate']:.2f}%\n")
            f.write(f"  Recognition Rate: {stats['recognition_rate']:.2f}%\n")
            f.write(f"  Avg Detection Confidence: {stats['avg_detection_confidence']:.4f}\n")
            f.write(f"  Avg Recognition Confidence: {stats['avg_recognition_confidence']:.4f}\n\n")
    
    return json_file, txt_file

def main():
    """Main execution function"""
    
    # Try to find the best available file
    test_files = ['test_interpolated.csv', 'test.csv']
    
    results = None
    used_file = None
    
    for filename in test_files:
        try:
            with open(filename, 'r') as f:
                used_file = filename
                results = calculate_performance_metrics(filename)
                break
        except FileNotFoundError:
            continue
    
    if not results:
        print("❌ No CSV test files found!")
        print("📁 Please ensure 'test.csv' or 'test_interpolated.csv' exists in the current directory.")
        return
    
    # Display comprehensive summary
    print("\n" + "=" * 80)
    print("📊 LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE ANALYSIS")
    print("=" * 80)
    
    info = results['dataset_info']
    det = results['detection_performance']
    rec = results['recognition_performance']
    comb = results['combined_performance']
    
    print(f"📁 Source File: {info['source_file']}")
    print(f"📋 Dataset: {info['total_frames']:,} frames from {info['unique_vehicles']} unique vehicles")
    print(f"⚙️  Thresholds: Detection ≥ {info['detection_threshold']}, Recognition ≥ {info['recognition_threshold']}")
    print()
    
    print("🎯 DETECTION PERFORMANCE:")
    print(f"   • Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%")
    print(f"   • Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%")
    print(f"   • Perfect Detections: {det['perfect_detections']:,} / {det['total_frames']:,}")
    print(f"   • Detection Attempts: {det['attempted_detections']:,} / {det['total_frames']:,}")
    print(f"   • Average Detection Confidence: {det['avg_detection_confidence']:.3f}")
    print()
    
    print("🔤 RECOGNITION PERFORMANCE:")
    print(f"   • Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%")
    print(f"   • Recognition Success Rate: {rec['recognition_success_rate']:.2f}%")
    print(f"   • Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%")
    print(f"   • Perfect Recognitions: {rec['perfect_recognitions']:,} / {rec['total_frames']:,}")
    print(f"   • Valid Recognitions: {rec['valid_recognitions']:,} / {rec['total_frames']:,}")
    print(f"   • Recognition Attempts: {rec['attempted_recognitions']:,} / {rec['total_frames']:,}")
    print(f"   • Average Recognition Confidence: {rec['avg_recognition_confidence']:.3f}")
    print()
    
    print("🏆 COMBINED PERFORMANCE (End-to-End):")
    print(f"   • Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%")
    print(f"   • Perfect Combined Results: {comb['perfect_combined']:,} / {comb['total_frames']:,}")
    print()
    
    # Show top performing vehicles
    vehicles = results['vehicle_performance']
    if vehicles:
        print("🚗 TOP PERFORMING VEHICLES (by recognition rate):")
        sorted_vehicles = sorted(vehicles.items(), 
                               key=lambda x: x[1]['recognition_rate'], 
                               reverse=True)[:5]
        
        for i, (vehicle, stats) in enumerate(sorted_vehicles, 1):
            print(f"   {i}. {vehicle}: {stats['recognition_rate']:.1f}% recognition rate "
                  f"({stats['total_frames']:,} frames)")
        print()
    
    # Performance summary insights
    print("📈 KEY INSIGHTS:")
    if det['perfect_detection_rate'] > 75:
        print("   ✅ Strong detection performance (>75%)")
    elif det['perfect_detection_rate'] > 50:
        print("   ⚠️  Moderate detection performance (50-75%)")
    else:
        print("   ❌ Low detection performance (<50%)")
        
    if rec['perfect_recognition_rate'] > 60:
        print("   ✅ Strong recognition performance (>60%)")
    elif rec['perfect_recognition_rate'] > 30:
        print("   ⚠️  Moderate recognition performance (30-60%)")
    else:
        print("   ❌ Low recognition performance (<30%)")
        
    if comb['perfect_combined_rate'] > 50:
        print("   ✅ Strong end-to-end performance (>50%)")
    elif comb['perfect_combined_rate'] > 25:
        print("   ⚠️  Moderate end-to-end performance (25-50%)")
    else:
        print("   ❌ Low end-to-end performance (<25%)")
    print()
    
    # Save results
    json_file, txt_file = save_results(results)
    
    print("💾 RESULTS SAVED:")
    print(f"   📄 {json_file}")
    print(f"   📄 {txt_file}")
    print()
    print("✅ Performance analysis complete!")

if __name__ == "__main__":
    main()
