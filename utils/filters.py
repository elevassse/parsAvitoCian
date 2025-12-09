# utils/filters.py
from typing import Any, Dict
import pandas as pd
from .data_utils import safe_lower, normalize_floor

class PropertyFilter:
    """Класс для фильтрации объектов недвижимости"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    def is_allowed_category(self, category: str) -> bool:
        """Проверка, разрешена ли категория"""
        category_lower = safe_lower(category)
        
        # Точно подходят
        if any(word in category_lower for word in ['торгов', 'магазин', 'shopping', 'shop', 'retail']):
            return True
        
        # Возможно подходят
        if any(word in category_lower for word in ['общепит', 'кафе', 'ресторан', 'свободного назначения', 
                                                   'freeappointment', 'free', 'общественное питание']):
            return True
        
        return False
    
    def is_trading_center(self, building_type: str) -> bool:
        """Проверка, является ли здание ТЦ"""
        if pd.isna(building_type):
            return False
        
        building_lower = safe_lower(building_type)
        return any(tc_type in building_lower for tc_type in self.config['building_types_tc'])
    
    def filter_row(self, row: pd.Series, 
                   category_col: str, 
                   floor_col: str, 
                   building_type_col: str) -> bool:
        """Фильтрация строки данных"""
        
        category = safe_lower(row.get(category_col, ''))
        floor = normalize_floor(row.get(floor_col))
        building_type = safe_lower(row.get(building_type_col, ''))
        
        # Проверяем категорию
        if not self.is_allowed_category(category):
            return False
        
        # Для торговых помещений и магазинов - всегда подходят
        if any(word in category for word in ['торгов', 'магазин', 'shopping', 'shop', 'retail']):
            return True
        
        # Для общепита и свободного назначения - дополнительные условия
        if any(word in category for word in ['общепит', 'кафе', 'ресторан', 'свободного назначения', 
                                             'freeappointment', 'free', 'общественное питание']):
            
            # В ТЦ - подходят на любом этаже
            if self.is_trading_center(building_type):
                return True
            
            # В прочих зданиях - только на 1 этаже
            if floor == self.config['min_floor_for_other']:
                return True
        
        return False
    
    # utils/filters.py (добавьте этот метод в класс PropertyFilter)
    def filter_row_debug(self, row: pd.Series, 
                         category_col: str, 
                         floor_col: str, 
                         building_type_col: str) -> Dict:
        """Отладочная версия фильтрации строки данных"""
        
        category = safe_lower(row.get(category_col, ''))
        floor = normalize_floor(row.get(floor_col))
        building_type = safe_lower(row.get(building_type_col, ''))
        
        result = {
            'category': category,
            'floor': floor,
            'building_type': building_type,
            'is_allowed_category': False,
            'is_trading_center': False,
            'final_result': False
        }
        
        # Проверяем категорию
        result['is_allowed_category'] = self.is_allowed_category(category)
        
        if not result['is_allowed_category']:
            return result
        
        # Для торговых помещений и магазинов - всегда подходят
        if any(word in category for word in ['торгов', 'магазин', 'shopping', 'shop', 'retail']):
            result['final_result'] = True
            return result
        
        # Для общепита и свободного назначения - дополнительные условия
        if any(word in category for word in ['общепит', 'кафе', 'ресторан', 'свободного назначения', 
                                             'freeappointment', 'free', 'общественное питание']):
            
            # В ТЦ - подходят на любом этаже
            result['is_trading_center'] = self.is_trading_center(building_type)
            if result['is_trading_center']:
                result['final_result'] = True
                return result
            
            # В прочих зданиях - только на 1 этаже
            if floor == self.config['min_floor_for_other']:
                result['final_result'] = True
                return result
        
        return result