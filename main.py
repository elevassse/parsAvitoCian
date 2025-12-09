# main.py
import os
import sys
from typing import Dict
import pandas as pd

# Добавляем пути к модулям
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import config
from processors.cian_processor import CianProcessor
from processors.avito_processor import AvitoProcessor  
from exporters.excel_exporter import ExcelExporter

def check_file_exists(file_path: str) -> bool:
    """Проверка существования файла"""
    if not os.path.exists(file_path):
        print(f"Ошибка: Файл '{file_path}' не найден!")
        return False
    return True

def main():
    print("="*50)
    print("ПАРСЕР КОММЕРЧЕСКОЙ НЕДВИЖИМОСТИ")
    print("="*50)
    
    # Проверка входного файла
    input_file = config.FILE_CONFIG['input_file']
    if not check_file_exists(input_file):
        return
    
    # Создание процессоров
    filter_config = {
        'filter_config': config.FILTER_CONFIG,
        'processing_config': config.PROCESSING_CONFIG,
    }
    
    processors = {
        'ЦИАН': CianProcessor(filter_config),
        'Авито': AvitoProcessor(filter_config),
    }
    
    # Обработка данных
    all_data = {}
    
    for source_name, processor in processors.items():
        print(f"\nОбработка данных {source_name}...")
        data = processor.process(input_file)
        
        if not data.empty:
            all_data[source_name] = data
            print(f"{source_name}: Обработано {len(data)} записей")
        else:
            print(f"{source_name}: Данные не найдены или не соответствуют критериям")
    
    if not all_data:
        print("\nНе найдено подходящих данных для экспорта")
        return
    
    # Экспорт данных
    print("\n" + "="*50)
    print("ЭКСПОРТ ДАННЫХ")
    print("="*50)
    
    exporter = ExcelExporter()
    output_file = exporter.export(all_data)
    
    # Генерация сводной информации
    summary = exporter.generate_summary(all_data)
    
    print("\n" + "="*50)
    print("СВОДНАЯ ИНФОРМАЦИЯ")
    print("="*50)
    
    for source_name, stats in summary.items():
        if source_name != 'total':
            print(f"\n{source_name}:")
            print(f"  Количество объявлений: {stats['count']}")
            
            if stats['types']:
                print(f"  Типы помещений:")
                for prop_type, count in stats['types'].items():
                    print(f"    - {prop_type}: {count}")
    
    print(f"\nИТОГО: {summary.get('total', 0)} объявлений")
    print(f"\nРезультаты сохранены в файл: {output_file}")

if __name__ == "__main__":
    main()