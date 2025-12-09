# processors/cian_processor.py
import pandas as pd
from typing import Dict, Optional
from .base_processor import BaseDataProcessor
from utils.data_utils import extract_cadastral as extract_cadastral_util, safe_lower
import config

class CianProcessor(BaseDataProcessor):
    """Обработчик данных ЦИАН"""
    
    def __init__(self, config_dict: Dict):
        super().__init__(config_dict)
        self.source_name = "ЦИАН"
    
    def load_data(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Загрузка данных ЦИАН"""
        # Ищем лист с ЦИАН
        xl = pd.ExcelFile(file_path)
        cian_sheets = [sheet for sheet in xl.sheet_names 
                      if config.FILE_CONFIG['cian_sheet_pattern'].lower() in sheet.lower()]
        
        if not cian_sheets:
            return pd.DataFrame()
        
        sheet_name = cian_sheets[0]
        return pd.read_excel(file_path, sheet_name=sheet_name)
    
    def extract_cadastral(self, row: pd.Series) -> Optional[str]:
        """Извлечение кадастрового номера для ЦИАН"""
        description = row.get('Описание', '')
        return extract_cadastral_util(description, config.PROCESSING_CONFIG['cadastral_pattern'])
    
    def determine_type(self, row: pd.Series) -> str:
        """Определение типа помещения для ЦИАН"""
        category = row.get('Категория', '')
        
        type_mapping = {
            'торгов': 'торговое',
            'shopping': 'торговое',
            'trading': 'торговое',
            'магазин': 'магазин',
            'shop': 'магазин',
            'свободного': 'свободного назначения',
            'freeappointment': 'свободного назначения',
            'flexiblepurpose': 'свободного назначения',
            'кафе': 'общепит',
            'ресторан': 'общепит',
            'cafe': 'общепит',
            'общепит': 'общепит',
            'офис': 'офис',
            'office': 'офис',
            'склад': 'склад',
            'warehouse': 'склад',
            'здание': 'здание',
            'building': 'здание',
            'бизнес': 'готовый бизнес',
            'business': 'готовый бизнес'
        }
        
        category_lower = safe_lower(category)
        for key, value in type_mapping.items():
            if key in category_lower:
                return value
        
        return category_lower if category_lower else 'неизвестно'
    
    def map_columns(self) -> Dict[str, str]:
        """Маппинг колонок ЦИАН"""
        return {
            'долгота': 'долгота',
            'широта': 'широта',
            'адрес': 'address.full',
            'ссылка': 'Ссылка',
            'id': 'id',
            'дата публикации объявления': 'creationDate',
            'дата редактирования объявления': 'ДатаРедактирования',
            'дата скачивания в файл': 'Загружено',
            'описание': 'Описание',
            'кадастровый номер': 'Кадастровый номер',
            'общая площадь': 'Общая',
            'торговая площадь': 'building.totalArea',
            'тип': 'Тип помещения',
            'класс': 'building.classType',
            'назначение': 'specialties.rusName',
            'состояние': 'conditionType',
            'планировка': 'layout',
            'мощность электричества': 'electricityPower',
            'вход': 'building.accessType',
            'витринные окна': 'hasShopWindows',
            'этаж': 'Этаж',
            'всего этажей в здании': 'Этажность',
            'тип здания': 'building.type',
            'название здания': 'building.name',
            'материал стен': 'building.houseMaterialType',
            'парковка': 'Парковка',
            'цена всего': 'Цена',
            'цена за 1 м2': 'pricePerUnitArea',
            'НДС': 'bargainTerms.vatType',
            'высота потолка': 'Потолок',
            'тип отопления': 'building.heatingType',
        }
    
    def find_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """Поиск колонок для ЦИАН (упрощенный, так как структура известна)"""
        return {
            'category': 'Категория',
            'floor': 'Этаж',
            'building_type': 'building.type',
            'description': 'Описание',
            'address': 'address.full',
            'url': 'Ссылка',
            'price': 'Цена',
            'area': 'Общая',
        }