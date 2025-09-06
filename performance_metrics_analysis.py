#!/usr/bin/env python3
"""
License Plate Detection and Recognition Performance Metrics Analysis
Calculates detailed performance metrics including % perfect detection and % perfect recognition
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json
import os

class PerformanceAnalyzer:
    def __init__(self):
        self.results = {}
        self.detection_threshold = 0.5  # Minimum confidence for valid detection
        self.recognition_threshold = 0.3  # Minimum confidence for valid recognition
        
    def load_data(self, file_path):
        """Load the test results from CSV file"""
        try:
            # Handle the pipe-separated format with custom header
            with open(file_path, 'r') as f:
                lines = f.readlines()
            
            # Remove the line numbers and split by pipe
            processed_lines = []
            for line in lines:
                if '|' in line:
                    parts = line.strip().split('|', 1)
                    if len(parts) > 1:
                        processed_lines.append(parts[1])
            
            # Create temporary file for pandas to read
            temp_content = '\n'.join(processed_lines)
            
            # Use StringIO to create a file-like object
            from io import StringIO
            df = pd.read_csv(StringIO(temp_content))
            
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
    
    def analyze_detection_performance(self, df):
        """Analyze license plate detection performance"""
        total_frames = len(df)
        
        # Count detections with valid bounding boxes and confidence scores
        valid_detections = df[
            (df['license_plate_bbox_score'] > self.detection_threshold) &
            (df['license_plate_bbox'].notna()) &
            (df['license_plate_bbox'] != '')
        ]
        
        # Count frames with any detection attempt (including low confidence)
        attempted_detections = df[
            (df['license_plate_bbox_score'].notna()) &
            (df['license_plate_bbox_score'] > 0)
        ]
        
        detection_metrics = {
            'total_frames': total_frames,
            'valid_detections': len(valid_detections),
            'attempted_detections': len(attempted_detections),
            'perfect_detection_rate': (len(valid_detections) / total_frames) * 100,
            'detection_attempt_rate': (len(attempted_detections) / total_frames) * 100,
            'avg_detection_confidence': df['license_plate_bbox_score'].mean(),
            'max_detection_confidence': df['license_plate_bbox_score'].max(),
            'min_detection_confidence': df['license_plate_bbox_score'].min()
        }
        
        return detection_metrics, valid_detections
    
    def analyze_recognition_performance(self, df, valid_detections_df):
        """Analyze license plate text recognition performance"""
        
        # Overall recognition metrics
        total_frames = len(df)
        
        # Count valid recognitions (with readable text and good confidence)
        valid_recognitions = df[
            (df['license_number_score'] > self.recognition_threshold) &
            (df['license_number'].notna()) &
            (df['license_number'] != '') &
            (df['license_number'] != '0')
        ]
        
        # Recognition attempts (any non-zero score)
        attempted_recognitions = df[
            (df['license_number_score'].notna()) &
            (df['license_number_score'] > 0)
        ]
        
        # Perfect recognitions (high confidence + valid text)
        perfect_recognitions = df[
            (df['license_number_score'] > 0.5) &
            (df['license_number'].notna()) &
            (df['license_number'] != '') &
            (df['license_number'] != '0') &
            (df['license_number'].str.len() >= 5)  # Minimum realistic plate length
        ]
        
        recognition_metrics = {
            'total_frames': total_frames,
            'valid_recognitions': len(valid_recognitions),
            'attempted_recognitions': len(attempted_recognitions),
            'perfect_recognitions': len(perfect_recognitions),
            'perfect_recognition_rate': (len(perfect_recognitions) / total_frames) * 100,
            'recognition_success_rate': (len(valid_recognitions) / total_frames) * 100,
            'recognition_attempt_rate': (len(attempted_recognitions) / total_frames) * 100,
            'avg_recognition_confidence': df['license_number_score'].mean(),
            'max_recognition_confidence': df['license_number_score'].max(),
            'min_recognition_confidence': df['license_number_score'].min()
        }
        
        return recognition_metrics, valid_recognitions, perfect_recognitions
    
    def analyze_combined_performance(self, df):
        """Analyze combined detection + recognition performance"""
        total_frames = len(df)
        
        # Perfect end-to-end performance (both detection and recognition successful)
        perfect_combined = df[
            (df['license_plate_bbox_score'] > self.detection_threshold) &
            (df['license_number_score'] > self.recognition_threshold) &
            (df['license_number'].notna()) &
            (df['license_number'] != '') &
            (df['license_number'] != '0') &
            (df['license_number'].str.len() >= 5)
        ]
        
        combined_metrics = {
            'total_frames': total_frames,
            'perfect_combined': len(perfect_combined),
            'perfect_combined_rate': (len(perfect_combined) / total_frames) * 100
        }
        
        return combined_metrics, perfect_combined
    
    def analyze_by_vehicle(self, df):
        """Analyze performance by individual vehicle"""
        vehicle_stats = {}
        
        for car_id in df['car_id'].unique():
            if pd.notna(car_id):
                car_data = df[df['car_id'] == car_id]
                total_frames = len(car_data)
                
                valid_detections = len(car_data[
                    car_data['license_plate_bbox_score'] > self.detection_threshold
                ])
                
                valid_recognitions = len(car_data[
                    (car_data['license_number_score'] > self.recognition_threshold) &
                    (car_data['license_number'].notna()) &
                    (car_data['license_number'] != '') &
                    (car_data['license_number'] != '0')
                ])
                
                vehicle_stats[f'car_{int(car_id)}'] = {
                    'total_frames': total_frames,
                    'detection_rate': (valid_detections / total_frames) * 100,
                    'recognition_rate': (valid_recognitions / total_frames) * 100,
                    'avg_detection_confidence': car_data['license_plate_bbox_score'].mean(),
                    'avg_recognition_confidence': car_data['license_number_score'].mean()
                }
        
        return vehicle_stats
    
    def generate_report(self, test_file='test_interpolated.csv'):
        """Generate comprehensive performance report"""
        print("Loading test data...")
        df = self.load_data(test_file)
        
        if df is None:
            print("Failed to load data")
            return
        
        print("Analyzing detection performance...")
        detection_metrics, valid_detections_df = self.analyze_detection_performance(df)
        
        print("Analyzing recognition performance...")
        recognition_metrics, valid_recognitions_df, perfect_recognitions_df = self.analyze_recognition_performance(df, valid_detections_df)
        
        print("Analyzing combined performance...")
        combined_metrics, perfect_combined_df = self.analyze_combined_performance(df)
        
        print("Analyzing per-vehicle performance...")
        vehicle_metrics = self.analyze_by_vehicle(df)
        
        # Compile complete results
        self.results = {
            'analysis_timestamp': datetime.now().isoformat(),
            'dataset_info': {
                'total_frames': len(df),
                'unique_vehicles': df['car_id'].nunique(),
                'detection_threshold': self.detection_threshold,
                'recognition_threshold': self.recognition_threshold
            },
            'detection_performance': detection_metrics,
            'recognition_performance': recognition_metrics,
            'combined_performance': combined_metrics,
            'vehicle_performance': vehicle_metrics
        }
        
        return self.results
    
    def save_results(self, filename=None):
        """Save results to files"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f'performance_analysis_{timestamp}'
        
        # Save as JSON
        json_file = f'{filename}.json'
        with open(json_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        # Save as readable text report
        txt_file = f'{filename}.txt'
        self.create_text_report(txt_file)
        
        print(f"Results saved to {json_file} and {txt_file}")
    
    def create_text_report(self, filename):
        """Create a human-readable text report"""
        with open(filename, 'w') as f:
            f.write("LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE ANALYSIS\n")
            f.write("=" * 65 + "\n\n")
            
            f.write(f"Analysis Date: {self.results['analysis_timestamp']}\n")
            f.write(f"Total Frames Analyzed: {self.results['dataset_info']['total_frames']}\n")
            f.write(f"Unique Vehicles: {self.results['dataset_info']['unique_vehicles']}\n")
            f.write(f"Detection Threshold: {self.results['dataset_info']['detection_threshold']}\n")
            f.write(f"Recognition Threshold: {self.results['dataset_info']['recognition_threshold']}\n\n")
            
            # Detection Performance
            f.write("DETECTION PERFORMANCE\n")
            f.write("-" * 20 + "\n")
            det = self.results['detection_performance']
            f.write(f"Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%\n")
            f.write(f"Detection Attempt Rate: {det['detection_attempt_rate']:.2f}%\n")
            f.write(f"Average Detection Confidence: {det['avg_detection_confidence']:.4f}\n")
            f.write(f"Valid Detections: {det['valid_detections']}/{det['total_frames']}\n\n")
            
            # Recognition Performance
            f.write("RECOGNITION PERFORMANCE\n")
            f.write("-" * 22 + "\n")
            rec = self.results['recognition_performance']
            f.write(f"Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%\n")
            f.write(f"Recognition Success Rate: {rec['recognition_success_rate']:.2f}%\n")
            f.write(f"Recognition Attempt Rate: {rec['recognition_attempt_rate']:.2f}%\n")
            f.write(f"Average Recognition Confidence: {rec['avg_recognition_confidence']:.4f}\n")
            f.write(f"Perfect Recognitions: {rec['perfect_recognitions']}/{rec['total_frames']}\n\n")
            
            # Combined Performance
            f.write("COMBINED PERFORMANCE (Detection + Recognition)\n")
            f.write("-" * 45 + "\n")
            comb = self.results['combined_performance']
            f.write(f"Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%\n")
            f.write(f"Perfect Combined Results: {comb['perfect_combined']}/{comb['total_frames']}\n\n")
            
            # Vehicle Performance
            f.write("INDIVIDUAL VEHICLE PERFORMANCE\n")
            f.write("-" * 32 + "\n")
            for vehicle, stats in self.results['vehicle_performance'].items():
                f.write(f"{vehicle.upper()}:\n")
                f.write(f"  Frames: {stats['total_frames']}\n")
                f.write(f"  Detection Rate: {stats['detection_rate']:.2f}%\n")
                f.write(f"  Recognition Rate: {stats['recognition_rate']:.2f}%\n")
                f.write(f"  Avg Detection Conf: {stats['avg_detection_confidence']:.4f}\n")
                f.write(f"  Avg Recognition Conf: {stats['avg_recognition_confidence']:.4f}\n\n")

def main():
    """Run the performance analysis"""
    analyzer = PerformanceAnalyzer()
    
    # Check if interpolated file exists, otherwise use regular test file
    if os.path.exists('test_interpolated.csv'):
        results = analyzer.generate_report('test_interpolated.csv')
    elif os.path.exists('test.csv'):
        results = analyzer.generate_report('test.csv')
    else:
        print("No test files found!")
        return
    
    # Print summary to console
    print("\n" + "="*60)
    print("PERFORMANCE SUMMARY")
    print("="*60)
    
    if results:
        det = results['detection_performance']
        rec = results['recognition_performance']
        comb = results['combined_performance']
        
        print(f"📊 Dataset: {results['dataset_info']['total_frames']} frames, {results['dataset_info']['unique_vehicles']} vehicles")
        print()
        print(f"🎯 DETECTION METRICS:")
        print(f"   • Perfect Detection Rate: {det['perfect_detection_rate']:.2f}%")
        print(f"   • Average Confidence: {det['avg_detection_confidence']:.3f}")
        print()
        print(f"🔍 RECOGNITION METRICS:")
        print(f"   • Perfect Recognition Rate: {rec['perfect_recognition_rate']:.2f}%")
        print(f"   • Recognition Success Rate: {rec['recognition_success_rate']:.2f}%")
        print(f"   • Average Confidence: {rec['avg_recognition_confidence']:.3f}")
        print()
        print(f"🏆 OVERALL PERFORMANCE:")
        print(f"   • Perfect End-to-End Rate: {comb['perfect_combined_rate']:.2f}%")
        print(f"   • Total Perfect Results: {comb['perfect_combined']}/{comb['total_frames']}")
        print()
        
        # Save results
        analyzer.save_results()
        print("✅ Detailed analysis saved to files")

if __name__ == "__main__":
    main()
