# exporters/excel_exporter.py
import pandas as pd
from typing import Dict
import config

class ExcelExporter:
    """Класс для экспорта данных в Excel"""
    
    def __init__(self, output_config: Dict = None):
        self.output_config = output_config or config.FILE_CONFIG
        self.required_columns = config.OUTPUT_COLUMNS
    
    def export(self, data_dict: Dict[str, pd.DataFrame], output_path: str = None):
        """Экспорт данных в Excel файл"""
        if output_path is None:
            output_path = self.output_config['output_file']
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Экспорт каждого источника на отдельный лист
            for source_name, data in data_dict.items():
                if not data.empty:
                    # Убеждаемся, что все необходимые колонки присутствуют
                    data = self._ensure_columns(data)
                    sheet_name = self._get_sheet_name(source_name)
                    data.to_excel(writer, sheet_name=sheet_name, index=False)
                    print(f"Экспортировано {len(data)} записей на лист '{sheet_name}'")
            
            # Создаем сводный лист со всеми данными
            all_data = self._combine_all_data(data_dict)
            if not all_data.empty:
                all_data.to_excel(writer, sheet_name='Все объявления', index=False)
                print(f"Экспортировано {len(all_data)} записей на лист 'Все объявления'")
        
        print(f"\nФайл успешно сохранен: {output_path}")
        return output_path
    
    def _ensure_columns(self, data: pd.DataFrame) -> pd.DataFrame:
        """Добавление отсутствующих колонок"""
        for col in self.required_columns:
            if col not in data.columns:
                data[col] = None
        
        # Упорядочиваем колонки
        existing_columns = [col for col in self.required_columns if col in data.columns]
        additional_columns = [col for col in data.columns if col not in self.required_columns]
        
        return data[existing_columns + additional_columns]
    
    def _get_sheet_name(self, source_name: str) -> str:
        """Получение имени листа"""
        # Ограничиваем длину имени листа (Excel максимум 31 символ)
        sheet_name = source_name[:31]
        
        # Заменяем недопустимые символы
        invalid_chars = ['\\', '/', '*', '?', ':', '[', ']']
        for char in invalid_chars:
            sheet_name = sheet_name.replace(char, '_')
        
        return sheet_name
    
    def _combine_all_data(self, data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Объединение всех данных"""
        all_data = []
        for source_name, data in data_dict.items():
            if not data.empty:
                data_copy = data.copy()
                if 'источник' not in data_copy.columns:
                    data_copy['источник'] = source_name
                all_data.append(data_copy)
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()
    
    def generate_summary(self, data_dict: Dict[str, pd.DataFrame]) -> Dict:
        """Генерация сводной информации"""
        summary = {}
        total = 0
        
        for source_name, data in data_dict.items():
            if not data.empty:
                count = len(data)
                summary[source_name] = {
                    'count': count,
                    'types': data['тип'].value_counts().to_dict() if 'тип' in data.columns else {},
                    'price_stats': {
                        'min': data['цена всего'].min() if 'цена всего' in data.columns else None,
                        'max': data['цена всего'].max() if 'цена всего' in data.columns else None,
                        'mean': data['цена всего'].mean() if 'цена всего' in data.columns else None,
                    }
                }
                total += count
        
        summary['total'] = total
        return summary