import re
import json
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from collections import defaultdict
from datetime import datetime
import os

class PerformanceAnalyzer:
    def __init__(self, log_file=None):
        self.log_file = log_file
        self.detection_data = []
        self.timing_data = []
        self.inference_times = []
        self.frame_count = 0
        
    def parse_log_output(self, log_text):
        """Parse the log output from the YOLO detection script"""
        lines = log_text.split('\n')
        
        vehicle_pattern = r'(\d+) cars?(?:, (\d+) buss?)?(?:, (\d+) trucks?)?'
        license_pattern = r'(\d+) License_Plates?'
        timing_pattern = r'Speed: ([\d.]+)ms preprocess, ([\d.]+)ms inference, ([\d.]+)ms postprocess'
        resolution_pattern = r'(\d+)x(\d+)'
        
        current_frame = {}
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines and non-detection lines
            if not line or 'Using CPU' in line or 'warnings.warn' in line:
                continue
                
            # Parse detection results
            if 'cars' in line or 'buss' in line or 'trucks' in line:
                # Extract resolution
                res_match = re.search(resolution_pattern, line)
                if res_match:
                    current_frame['resolution'] = (int(res_match.group(1)), int(res_match.group(2)))
                
                # Extract vehicle counts
                vehicle_match = re.search(vehicle_pattern, line)
                if vehicle_match:
                    current_frame['cars'] = int(vehicle_match.group(1)) if vehicle_match.group(1) else 0
                    current_frame['buses'] = int(vehicle_match.group(2)) if vehicle_match.group(2) else 0
                    current_frame['trucks'] = int(vehicle_match.group(3)) if vehicle_match.group(3) else 0
                    current_frame['total_vehicles'] = current_frame['cars'] + current_frame['buses'] + current_frame['trucks']
                
                # Extract timing for vehicle detection
                timing_match = re.search(timing_pattern, line)
                if timing_match:
                    current_frame['vehicle_preprocess'] = float(timing_match.group(1))
                    current_frame['vehicle_inference'] = float(timing_match.group(2))
                    current_frame['vehicle_postprocess'] = float(timing_match.group(3))
                    current_frame['vehicle_total'] = sum([current_frame['vehicle_preprocess'], 
                                                         current_frame['vehicle_inference'], 
                                                         current_frame['vehicle_postprocess']])
            
            # Parse license plate detection
            elif 'License_Plate' in line:
                # Extract license plate count
                license_match = re.search(license_pattern, line)
                if license_match:
                    current_frame['license_plates'] = int(license_match.group(1))
                
                # Extract timing for license plate detection
                timing_match = re.search(timing_pattern, line)
                if timing_match:
                    current_frame['license_preprocess'] = float(timing_match.group(1))
                    current_frame['license_inference'] = float(timing_match.group(2))
                    current_frame['license_postprocess'] = float(timing_match.group(3))
                    current_frame['license_total'] = sum([current_frame['license_preprocess'], 
                                                         current_frame['license_inference'], 
                                                         current_frame['license_postprocess']])
                
                # Frame complete, add to data
                if current_frame:
                    current_frame['frame_id'] = len(self.detection_data)
                    current_frame['total_processing_time'] = current_frame.get('vehicle_total', 0) + current_frame.get('license_total', 0)
                    self.detection_data.append(current_frame.copy())
                    current_frame = {}
        
        self.frame_count = len(self.detection_data)
        
    def calculate_detection_metrics(self):
        """Calculate detection performance metrics"""
        if not self.detection_data:
            return {}
        
        df = pd.DataFrame(self.detection_data)
        
        metrics = {
            'total_frames_processed': len(df),
            'detection_stats': {
                'vehicles': {
                    'total_detected': df[['cars', 'buses', 'trucks']].sum().sum(),
                    'avg_per_frame': df['total_vehicles'].mean(),
                    'max_per_frame': df['total_vehicles'].max(),
                    'min_per_frame': df['total_vehicles'].min(),
                    'std_per_frame': df['total_vehicles'].std(),
                    'cars_total': df['cars'].sum(),
                    'buses_total': df['buses'].sum(),
                    'trucks_total': df['trucks'].sum()
                },
                'license_plates': {
                    'total_detected': df['license_plates'].sum(),
                    'avg_per_frame': df['license_plates'].mean(),
                    'max_per_frame': df['license_plates'].max(),
                    'min_per_frame': df['license_plates'].min(),
                    'std_per_frame': df['license_plates'].std(),
                    'detection_rate': (df['license_plates'] > 0).mean() * 100  # % of frames with license plates
                }
            }
        }
        
        return metrics
    
    def calculate_timing_metrics(self):
        """Calculate timing and performance metrics"""
        if not self.detection_data:
            return {}
        
        df = pd.DataFrame(self.detection_data)
        
        timing_metrics = {
            'vehicle_detection': {
                'avg_preprocess_ms': df['vehicle_preprocess'].mean(),
                'avg_inference_ms': df['vehicle_inference'].mean(),
                'avg_postprocess_ms': df['vehicle_postprocess'].mean(),
                'avg_total_ms': df['vehicle_total'].mean(),
                'max_inference_ms': df['vehicle_inference'].max(),
                'min_inference_ms': df['vehicle_inference'].min(),
                'std_inference_ms': df['vehicle_inference'].std()
            },
            'license_plate_detection': {
                'avg_preprocess_ms': df['license_preprocess'].mean(),
                'avg_inference_ms': df['license_inference'].mean(),
                'avg_postprocess_ms': df['license_postprocess'].mean(),
                'avg_total_ms': df['license_total'].mean(),
                'max_inference_ms': df['license_inference'].max(),
                'min_inference_ms': df['license_inference'].min(),
                'std_inference_ms': df['license_inference'].std()
            },
            'overall_performance': {
                'avg_total_processing_time_ms': df['total_processing_time'].mean(),
                'max_total_processing_time_ms': df['total_processing_time'].max(),
                'min_total_processing_time_ms': df['total_processing_time'].min(),
                'estimated_fps': 1000 / df['total_processing_time'].mean() if df['total_processing_time'].mean() > 0 else 0,
                'throughput_frames_per_second': len(df) / (df['total_processing_time'].sum() / 1000)
            }
        }
        
        return timing_metrics
    
    def calculate_efficiency_metrics(self):
        """Calculate efficiency and resource utilization metrics"""
        if not self.detection_data:
            return {}
        
        df = pd.DataFrame(self.detection_data)
        
        efficiency_metrics = {
            'detection_efficiency': {
                'vehicles_per_ms': df['total_vehicles'].sum() / df['vehicle_total'].sum(),
                'license_plates_per_ms': df['license_plates'].sum() / df['license_total'].sum(),
                'avg_objects_per_frame': (df['total_vehicles'] + df['license_plates']).mean(),
                'detection_density': df['license_plates'].sum() / df['total_vehicles'].sum() if df['total_vehicles'].sum() > 0 else 0
            },
            'processing_distribution': {
                'vehicle_processing_percentage': (df['vehicle_total'].sum() / df['total_processing_time'].sum()) * 100,
                'license_processing_percentage': (df['license_total'].sum() / df['total_processing_time'].sum()) * 100,
                'inference_vs_preprocessing': {
                    'vehicle_inference_ratio': df['vehicle_inference'].mean() / df['vehicle_total'].mean(),
                    'license_inference_ratio': df['license_inference'].mean() / df['license_total'].mean()
                }
            }
        }
        
        return efficiency_metrics
    
    def generate_visualizations(self, save_dir="performance_reports"):
        """Generate performance visualization plots"""
        if not self.detection_data:
            print("No data available for visualization")
            return
        
        os.makedirs(save_dir, exist_ok=True)
        df = pd.DataFrame(self.detection_data)
        
        # 1. Detection counts over time
        plt.figure(figsize=(15, 10))
        
        plt.subplot(2, 3, 1)
        plt.plot(df['frame_id'], df['total_vehicles'], label='Vehicles', color='blue')
        plt.plot(df['frame_id'], df['license_plates'], label='License Plates', color='red')
        plt.xlabel('Frame Number')
        plt.ylabel('Detection Count')
        plt.title('Detections Over Time')
        plt.legend()
        plt.grid(True)
        
        # 2. Processing time distribution
        plt.subplot(2, 3, 2)
        plt.hist([df['vehicle_inference'], df['license_inference']], 
                bins=30, alpha=0.7, label=['Vehicle Inference', 'License Inference'])
        plt.xlabel('Inference Time (ms)')
        plt.ylabel('Frequency')
        plt.title('Inference Time Distribution')
        plt.legend()
        
        # 3. Processing time components
        plt.subplot(2, 3, 3)
        components = ['Preprocess', 'Inference', 'Postprocess']
        vehicle_times = [df['vehicle_preprocess'].mean(), 
                        df['vehicle_inference'].mean(), 
                        df['vehicle_postprocess'].mean()]
        license_times = [df['license_preprocess'].mean(), 
                        df['license_inference'].mean(), 
                        df['license_postprocess'].mean()]
        
        x = np.arange(len(components))
        width = 0.35
        plt.bar(x - width/2, vehicle_times, width, label='Vehicle Detection')
        plt.bar(x + width/2, license_times, width, label='License Detection')
        plt.xlabel('Processing Stage')
        plt.ylabel('Average Time (ms)')
        plt.title('Processing Time Breakdown')
        plt.xticks(x, components)
        plt.legend()
        
        # 4. Detection correlation
        plt.subplot(2, 3, 4)
        plt.scatter(df['total_vehicles'], df['license_plates'], alpha=0.6)
        plt.xlabel('Total Vehicles Detected')
        plt.ylabel('License Plates Detected')
        plt.title('Vehicle vs License Plate Detection Correlation')
        plt.grid(True)
        
        # 5. Performance over time
        plt.subplot(2, 3, 5)
        plt.plot(df['frame_id'], df['total_processing_time'], color='green')
        plt.xlabel('Frame Number')
        plt.ylabel('Total Processing Time (ms)')
        plt.title('Processing Time Over Time')
        plt.grid(True)
        
        # 6. Detection efficiency
        plt.subplot(2, 3, 6)
        efficiency = (df['total_vehicles'] + df['license_plates']) / df['total_processing_time']
        plt.plot(df['frame_id'], efficiency, color='purple')
        plt.xlabel('Frame Number')
        plt.ylabel('Objects Detected per ms')
        plt.title('Detection Efficiency Over Time')
        plt.grid(True)
        
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, 'performance_dashboard.png'), dpi=300, bbox_inches='tight')
        plt.show()
    
    def generate_report(self, output_file="performance_report.json"):
        """Generate comprehensive performance report"""
        detection_metrics = self.calculate_detection_metrics()
        timing_metrics = self.calculate_timing_metrics()
        efficiency_metrics = self.calculate_efficiency_metrics()
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'total_frames_analyzed': self.frame_count,
                'analysis_version': '1.0'
            },
            'detection_performance': detection_metrics,
            'timing_performance': timing_metrics,
            'efficiency_metrics': efficiency_metrics,
            'summary': self._generate_summary(detection_metrics, timing_metrics, efficiency_metrics)
        }
        
        # Save to JSON
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        # Print summary
        self._print_summary_report(report)
        
        return report
    
    def _generate_summary(self, detection_metrics, timing_metrics, efficiency_metrics):
        """Generate executive summary"""
        if not detection_metrics:
            return "No data available for summary"
            
        summary = {
            'overall_performance_grade': self._calculate_performance_grade(timing_metrics),
            'key_findings': [],
            'recommendations': []
        }
        
        # Key findings
        avg_fps = timing_metrics.get('overall_performance', {}).get('estimated_fps', 0)
        total_detections = detection_metrics.get('detection_stats', {}).get('vehicles', {}).get('total_detected', 0)
        license_detection_rate = detection_metrics.get('detection_stats', {}).get('license_plates', {}).get('detection_rate', 0)
        
        summary['key_findings'] = [
            f"Average processing speed: {avg_fps:.2f} FPS",
            f"Total vehicles detected: {total_detections}",
            f"License plate detection rate: {license_detection_rate:.1f}% of frames",
            f"Average inference time: {timing_metrics.get('vehicle_detection', {}).get('avg_inference_ms', 0):.1f}ms (vehicles), {timing_metrics.get('license_plate_detection', {}).get('avg_inference_ms', 0):.1f}ms (license plates)"
        ]
        
        # Recommendations
        if avg_fps < 10:
            summary['recommendations'].append("Consider GPU acceleration for better performance")
        if license_detection_rate < 80:
            summary['recommendations'].append("License plate detection rate could be improved with better training data or model tuning")
        if timing_metrics.get('vehicle_detection', {}).get('std_inference_ms', 0) > 20:
            summary['recommendations'].append("High variance in inference times - consider model optimization")
            
        return summary
    
    def _calculate_performance_grade(self, timing_metrics):
        """Calculate overall performance grade"""
        if not timing_metrics:
            return "N/A"
            
        fps = timing_metrics.get('overall_performance', {}).get('estimated_fps', 0)
        
        if fps >= 30:
            return "A (Excellent)"
        elif fps >= 20:
            return "B (Good)"
        elif fps >= 10:
            return "C (Fair)"
        elif fps >= 5:
            return "D (Poor)"
        else:
            return "F (Very Poor)"
    
    def _print_summary_report(self, report):
        """Print a formatted summary report"""
        print("\n" + "="*80)
        print("LICENSE PLATE DETECTION & RECOGNITION PERFORMANCE REPORT")
        print("="*80)
        
        print(f"\nReport Generated: {report['report_metadata']['generated_at']}")
        print(f"Total Frames Analyzed: {report['report_metadata']['total_frames_analyzed']}")
        
        # Detection Performance
        print(f"\n{'DETECTION PERFORMANCE':-^50}")
        if 'detection_performance' in report and report['detection_performance']:
            det_stats = report['detection_performance']['detection_stats']
            print(f"Total Vehicles Detected: {det_stats['vehicles']['total_detected']}")
            print(f"  - Cars: {det_stats['vehicles']['cars_total']}")
            print(f"  - Buses: {det_stats['vehicles']['buses_total']}")
            print(f"  - Trucks: {det_stats['vehicles']['trucks_total']}")
            print(f"Average Vehicles per Frame: {det_stats['vehicles']['avg_per_frame']:.2f}")
            
            print(f"\nTotal License Plates Detected: {det_stats['license_plates']['total_detected']}")
            print(f"License Plate Detection Rate: {det_stats['license_plates']['detection_rate']:.1f}% of frames")
            print(f"Average License Plates per Frame: {det_stats['license_plates']['avg_per_frame']:.2f}")
        
        # Timing Performance
        print(f"\n{'TIMING PERFORMANCE':-^50}")
        if 'timing_performance' in report and report['timing_performance']:
            timing = report['timing_performance']
            print(f"Vehicle Detection:")
            print(f"  - Average Inference Time: {timing['vehicle_detection']['avg_inference_ms']:.2f}ms")
            print(f"  - Average Total Time: {timing['vehicle_detection']['avg_total_ms']:.2f}ms")
            
            print(f"License Plate Detection:")
            print(f"  - Average Inference Time: {timing['license_plate_detection']['avg_inference_ms']:.2f}ms")
            print(f"  - Average Total Time: {timing['license_plate_detection']['avg_total_ms']:.2f}ms")
            
            print(f"Overall Performance:")
            print(f"  - Estimated FPS: {timing['overall_performance']['estimated_fps']:.2f}")
            print(f"  - Average Processing Time: {timing['overall_performance']['avg_total_processing_time_ms']:.2f}ms per frame")
        
        # Summary
        print(f"\n{'SUMMARY':-^50}")
        if 'summary' in report:
            summary = report['summary']
            print(f"Performance Grade: {summary['overall_performance_grade']}")
            
            print("\nKey Findings:")
            for finding in summary['key_findings']:
                print(f"  • {finding}")
            
            if summary['recommendations']:
                print("\nRecommendations:")
                for rec in summary['recommendations']:
                    print(f"  • {rec}")
        
        print("\n" + "="*80)


def analyze_performance_from_file(log_file_path):
    """Analyze performance from a log file"""
    analyzer = PerformanceAnalyzer()
    
    try:
        with open(log_file_path, 'r') as f:
            log_content = f.read()
        
        analyzer.parse_log_output(log_content)
        report = analyzer.generate_report()
        analyzer.generate_visualizations()
        
        return report
    except FileNotFoundError:
        print(f"Log file not found: {log_file_path}")
        return None


def analyze_performance_from_text(log_text):
    """Analyze performance from log text directly"""
    analyzer = PerformanceAnalyzer()
    analyzer.parse_log_output(log_text)
    report = analyzer.generate_report()
    analyzer.generate_visualizations()
    
    return report


if __name__ == "__main__":
    # Example usage - you can replace this with your actual log output
    sample_log = """
    # This would be replaced with actual log output from your detection script
    """
    
    print("Performance Analyzer Ready!")
    print("To use:")
    print("1. analyzer = PerformanceAnalyzer()")
    print("2. analyzer.parse_log_output(your_log_text)")
    print("3. report = analyzer.generate_report()")
    print("4. analyzer.generate_visualizations()")
