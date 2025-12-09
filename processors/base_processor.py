# processors/base_processor.py
from abc import ABC, abstractmethod
import pandas as pd
from typing import Dict, Optional
from utils.data_utils import find_column_by_pattern, get_column_value
from utils.filters import PropertyFilter

class BaseDataProcessor(ABC):
    """Базовый класс для обработки данных"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.filter = PropertyFilter(config.get('filter_config', {}))
        self.source_name = "Базовый"
    
    @abstractmethod
    def load_data(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Загрузка данных из файла"""
        pass
    
    @abstractmethod
    def extract_cadastral(self, row: pd.Series) -> Optional[str]:
        """Извлечение кадастрового номера"""
        pass
    
    @abstractmethod
    def determine_type(self, row: pd.Series) -> str:
        """Определение типа помещения"""
        pass
    
    @abstractmethod
    def map_columns(self) -> Dict[str, str]:
        """Маппинг колонок к общему формату"""
        pass
    
    def find_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """Поиск необходимых колонок в данных"""
        return {
            'category': find_column_by_pattern(df, ['категория', 'category', 'тип']),
            'floor': find_column_by_pattern(df, ['этаж', 'floor']),
            'building_type': find_column_by_pattern(df, ['тип здания', 'building.type', 'building_type']),
            'description': find_column_by_pattern(df, ['описание', 'description', 'текст']),
            'address': find_column_by_pattern(df, ['адрес', 'address', 'location']),
            'url': find_column_by_pattern(df, ['ссылка', 'url', 'link']),
            'price': find_column_by_pattern(df, ['цена', 'стоимость', 'price']),
            'area': find_column_by_pattern(df, ['площадь', 'area', 'total']),
        }
    
    def process(self, file_path: str) -> pd.DataFrame:
        """Основной метод обработки данных"""
        print(f"{self.source_name}: Начинаю обработку...")
        
        # Загрузка данных
        df = self.load_data(file_path)
        if df.empty:
            print(f"{self.source_name}: Данные не найдены")
            return pd.DataFrame()
        
        print(f"{self.source_name}: Загружено {len(df)} записей")
        
        # Поиск колонок
        column_map = self.find_columns(df)
        
        # Фильтрация данных
        filtered_indices = []
        for idx, row in df.iterrows():
            if self.filter.filter_row(
                row, 
                column_map['category'], 
                column_map['floor'], 
                column_map['building_type']
            ):
                filtered_indices.append(idx)
        
        filtered_df = df.loc[filtered_indices].copy()
        print(f"{self.source_name}: Отфильтровано {len(filtered_df)} записей")
        
        if filtered_df.empty:
            return pd.DataFrame()
        
        # Извлечение дополнительной информации
        filtered_df['Кадастровый номер'] = filtered_df.apply(self.extract_cadastral, axis=1)
        filtered_df['Тип помещения'] = filtered_df.apply(self.determine_type, axis=1)
        
        # Преобразование в общий формат
        result = self.transform_to_common_format(filtered_df, column_map)
        
        # Добавление источника
        result['источник'] = self.source_name
        
        return result
    
    def transform_to_common_format(self, df: pd.DataFrame, column_map: Dict) -> pd.DataFrame:
        """Преобразование в общий формат"""
        result = pd.DataFrame()
        mapping = self.map_columns()
        
        for target_col, source_info in mapping.items():
            if isinstance(source_info, str):
                # Прямое соответствие
                if source_info in df.columns:
                    result[target_col] = df[source_info]
                else:
                    result[target_col] = None
            elif isinstance(source_info, dict):
                # Сложное преобразование
                if 'type' in source_info and source_info['type'] == 'calculated':
                    # Вычисляемое поле, пропускаем для сейчас
                    result[target_col] = None
                else:
                    result[target_col] = self.apply_complex_mapping(df, source_info)
            else:
                result[target_col] = None
        
        return result
    
    def apply_complex_mapping(self, df: pd.DataFrame, mapping_info: Dict) -> pd.Series:
        """Применение сложного маппинга"""
        # По умолчанию возвращаем None
        # Может быть переопределено в дочерних классах
        return pd.Series([None] * len(df))
    
    def get_missing_columns(self, result_df: pd.DataFrame, required_columns: list) -> list:
        """Получение списка отсутствующих колонок"""
        return [col for col in required_columns if col not in result_df.columns]