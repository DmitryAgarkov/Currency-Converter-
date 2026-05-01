"""
Currency Converter - Конвертер валют
Автор: Агарков Дмитрий
Описание: GUI-приложение для конвертации валют с использованием внешнего API
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import json
import os
from datetime import datetime

# ===== КОНФИГУРАЦИЯ =====
# Способ 1: Прямая вставка ключа (простой, но менее безопасный)
# API_KEY = "ваш_ключ_здесь"

# Способ 2: Загрузка из переменных окружения (рекомендуемый)
# Для работы нужно установить python-dotenv и создать файл .env
try:
    from dotenv import load_dotenv
    load_dotenv()  # Загружает переменные из файла .env
    API_KEY = os.getenv("API_KEY", "ВАШ_API_КЛЮЧ_ПО_УМОЛЧАНИЮ")
except ImportError:
    # Если python-dotenv не установлен, используем заглушку
    API_KEY = "ВАШ_API_КЛЮЧ"  # Замените на ваш ключ

API_URL = "https://v6.exchangerate-api.com/v6"

# Список поддерживаемых валют
CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CNY", "CHF", "CAD", "AUD", "RUB", "TRY", "INR", "BRL"]

class CurrencyConverter:
    """
    Основной класс приложения для конвертации валют.
    Управляет GUI, API-запросами, логикой конвертации и историей.
    """
    
    def __init__(self, root):
        """Инициализация приложения: настройка интерфейса, загрузка истории и курсов."""
        self.root = root
        self.root.title("Currency Converter - Конвертер валют")
        self.root.geometry("750x550")
        self.root.resizable(False, False)
        
        # Загрузка истории из JSON-файла (если существует)
        self.history_file = "history.json"
        self.history = self.load_history()
        
        # Словарь для хранения курсов валют (загружаются из API)
        self.rates = {}
        
        # Создание всех элементов интерфейса
        self.setup_ui()
        
        # Попытка загрузить актуальные курсы при старте
        self.fetch_rates()
    
    # ===== ИНТЕРФЕЙС =====
    def setup_ui(self):
        """Создание графического интерфейса пользователя."""
        # Основной контейнер с отступами
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок приложения
        title = ttk.Label(main_frame, text="💱 Конвертер валют", font=("Arial", 18, "bold"))
        title.grid(row=0, column=0, columnspan=4, pady=10)
        
        # === БЛОК КОНВЕРТАЦИИ (левая часть) ===
        
        # Поле: "Из валюты"
        ttk.Label(main_frame, text="Из валюты:", font=("Arial", 11)).grid(row=1, column=0, sticky=tk.W, pady=8)
        self.from_currency = ttk.Combobox(main_frame, values=CURRENCIES, font=("Arial", 11), 
                                          state="readonly", width=10)
        self.from_currency.set("RUB")  # По умолчанию рубли
        self.from_currency.grid(row=1, column=1, padx=5, pady=8)
        
        # Поле ввода суммы
        ttk.Label(main_frame, text="Сумма:", font=("Arial", 11)).grid(row=2, column=0, sticky=tk.W, pady=8)
        self.amount_entry = ttk.Entry(main_frame, font=("Arial", 11), width=20)
        self.amount_entry.grid(row=2, column=1, padx=5, pady=8)
        
        # Поле: "В валюту"
        ttk.Label(main_frame, text="В валюту:", font=("Arial", 11)).grid(row=3, column=0, sticky=tk.W, pady=8)
        self.to_currency = ttk.Combobox(main_frame, values=CURRENCIES, font=("Arial", 11),
                                        state="readonly", width=10)
        self.to_currency.set("USD")  # По умолчанию доллары
        self.to_currency.grid(row=3, column=1, padx=5, pady=8)
        
        # Кнопка запуска конвертации
        self.convert_btn = ttk.Button(main_frame, text="🔄 Конвертировать", command=self.convert)
        self.convert_btn.grid(row=4, column=0, columnspan=2, pady=15)
        
        # Метка для вывода результата
        self.result_label = ttk.Label(main_frame, text="", font=("Arial", 14, "bold"), foreground="green")
        self.result_label.grid(row=5, column=0, columnspan=2, pady=5)
        
        # Метка для отображения текущего курса
        self.rate_info = ttk.Label(main_frame, text="", font=("Arial", 9), foreground="gray")
        self.rate_info.grid(row=6, column=0, columnspan=2, pady=5)
        
        # === ТАБЛИЦА ИСТОРИИ (правая часть) ===
        history_frame = ttk.LabelFrame(main_frame, text="📜 История конвертаций", padding="10")
        history_frame.grid(row=1, column=2, rowspan=7, padx=20, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Определение колонок таблицы
        columns = ("Дата", "Сумма", "Из", "В", "Результат")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=15)
        
        # Настройка заголовков и ширины колонок
        self.history_tree.heading("Дата", text="Дата")
        self.history_tree.heading("Сумма", text="Сумма")
        self.history_tree.heading("Из", text="Из")
        self.history_tree.heading("В", text="В")
        self.history_tree.heading("Результат", text="Результат")
        
        self.history_tree.column("Дата", width=120)
        self.history_tree.column("Сумма", width=80)
        self.history_tree.column("Из", width=50)
        self.history_tree.column("В", width=50)
        self.history_tree.column("Результат", width=100)
        
        # Скроллбар для таблицы истории
        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # === КНОПКИ УПРАВЛЕНИЯ ===
        # Кнопка загрузки истории из файла
        load_btn = ttk.Button(main_frame, text="📂 Загрузить историю", command=self.load_history_from_file)
        load_btn.grid(row=7, column=0, padx=5, pady=5)
        
        # Кнопка очистки истории
        clear_btn = ttk.Button(main_frame, text="🗑 Очистить историю", command=self.clear_history)
        clear_btn.grid(row=7, column=1, padx=5, pady=5)
        
        # Статус-бар внизу окна
        self.status_bar = ttk.Label(self.root, text="✅ Готов к работе", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Начальное заполнение таблицы истории
        self.update_history_table()
    
    # ===== РАБОТА С API =====
    def fetch_rates(self):
        """
        Получение актуальных курсов валют с API.
        Использует базовую валюту RUB (российский рубль).
        При ошибке или отсутствии ключа переключается в демо-режим.
        """
        # Проверка: указан ли API-ключ
        if API_KEY == "ВАШ_API_КЛЮЧ" or API_KEY == "ВАШ_API_КЛЮЧ_ПО_УМОЛЧАНИЮ":
            self.status_bar.config(text="⚠️ Введите API ключ в коде или файле .env")
            messagebox.showwarning("API Key Required", 
                "Пожалуйста, получите бесплатный API ключ на exchangerate-api.com\n"
                "и настройте его через файл .env или в переменной API_KEY.\n\n"
                "Пока будут использоваться демо-курсы.")
            self.use_demo_rates()
            return
        
        try:
            self.status_bar.config(text="📡 Загрузка курсов валют...")
            self.root.update()  # Обновляем интерфейс, чтобы статус отобразился сразу
            
            # Отправка GET-запроса к API
            # В запросе указываем базовую валюту RUB
            response = requests.get(f"{API_URL}/{API_KEY}/latest/RUB", timeout=10)
            response.raise_for_status()  # Выбросит исключение при HTTP-ошибке
            
            data = response.json()
            
            # Проверяем успешность ответа от API
            if data.get("result") == "success":
                self.rates = data["conversion_rates"]
                current_time = datetime.now().strftime('%H:%M:%S')
                self.status_bar.config(text=f"✅ Курсы обновлены: {current_time}")
                messagebox.showinfo("Успех", "Курсы валют успешно загружены!")
            else:
                # Если API вернул ошибку (например, неверный ключ)
                self.use_demo_rates()
                
        except requests.exceptions.RequestException as e:
            # Ошибки сети, таймаута, недоступности сервера
            self.status_bar.config(text=f"❌ Ошибка API: {str(e)[:40]}")
            self.use_demo_rates()
    
    def use_demo_rates(self):
        """
        Режим работы с фиксированными курсами (демо-режим).
        Используется, когда API-ключ отсутствует или API недоступно.
        Курсы примерные, нужны только для демонстрации функционала.
        """
        self.rates = {
            "USD": 0.0108,   # 1 RUB = 0.0108 USD
            "EUR": 0.0099,   # 1 RUB = 0.0099 EUR
            "GBP": 0.0085,   # 1 RUB = 0.0085 GBP
            "JPY": 1.52,     # 1 RUB = 1.52 JPY
            "CNY": 0.077,    # 1 RUB = 0.077 CNY
            "CHF": 0.0096,   # 1 RUB = 0.0096 CHF
            "CAD": 0.0145,   # 1 RUB = 0.0145 CAD
            "AUD": 0.0159,   # 1 RUB = 0.0159 AUD
            "RUB": 1.0,      # Базовая валюта
            "TRY": 0.29,     # 1 RUB = 0.29 TRY
            "INR": 0.90,     # 1 RUB = 0.90 INR
            "BRL": 0.055     # 1 RUB = 0.055 BRL
        }
        self.status_bar.config(text="⚠️ Демо-режим: используются фиксированные курсы")
    
    # ===== ЛОГИКА КОНВЕРТАЦИИ =====
    def convert(self):
        """
        Основная функция конвертации валют.
        Включает:
        1. Проверку корректности ввода (не пусто, число, положительное)
        2. Расчёт результата по курсам из self.rates
        3. Отображение результата и текущего курса
        4. Сохранение операции в историю
        """
        # --- ПРОВЕРКА ВВОДА ---
        amount_str = self.amount_entry.get().strip()
        
        # Проверка на пустое поле
        if not amount_str:
            messagebox.showerror("Ошибка", "Введите сумму для конвертации")
            return
        
        # Проверка, что введено число (целое или дробное)
        try:
            amount = float(amount_str)
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод. Введите число (например: 100 или 50.5)")
            return
        
        # Проверка на положительность суммы
        if amount <= 0:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом")
            return
        
        # --- ПОЛУЧЕНИЕ ВАЛЮТ ---
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        
        # Проверка: загружены ли курсы
        if not self.rates:
            messagebox.showerror("Ошибка", "Курсы валют не загружены")
            return
        
        # --- РАСЧЁТ РЕЗУЛЬТАТА ---
        # Основная идея: все расчёты идут через рубль (RUB) как базовую валюту
        # Словарь self.rates содержит курсы ОТНОСИТЕЛЬНО РУБЛЯ:
        # Например: self.rates["USD"] = 0.0108 означает, что 1 RUB = 0.0108 USD
        
        try:
            # Случай 1: Конвертация ИЗ рублей (from_curr = RUB)
            if from_curr == "RUB":
                # Просто умножаем сумму на курс к целевой валюте
                # Например: 100 RUB * 0.0108 = 1.08 USD
                rate = self.rates.get(to_curr, 1)
                result = amount * rate
            
            # Случай 2: Конвертация В рубли (to_curr = RUB)
            elif to_curr == "RUB":
                # Нужно найти, сколько рублей стоит 1 единица исходной валюты
                # Если 1 RUB = 0.0108 USD, то 1 USD = 1 / 0.0108 ≈ 92.59 RUB
                rate = 1 / self.rates.get(from_curr, 1)
                result = amount * rate
            
            # Случай 3: Конвертация между двумя НЕ рублёвыми валютами (например, USD → EUR)
            else:
                # Шаг 1: переводим исходную валюту в рубли
                # Если 1 RUB = 0.0108 USD, то 1 USD = 1 / 0.0108 RUB
                rate_to_rub = 1 / self.rates.get(from_curr, 1)
                amount_in_rub = amount * rate_to_rub
                
                # Шаг 2: переводим рубли в целевую валюту
                rate_to_target = self.rates.get(to_curr, 1)
                result = amount_in_rub * rate_to_target
            
            # --- ОТОБРАЖЕНИЕ РЕЗУЛЬТАТА ---
            # Округляем до 4 знаков для наглядности
            self.result_label.config(text=f"{result:.4f} {to_curr}")
            
            # --- ОТОБРАЖЕНИЕ ТЕКУЩЕГО КУРСА ---
            if from_curr == "RUB":
                # Показываем прямой курс из рублей
                self.rate_info.config(text=f"Курс: 1 RUB = {rate:.4f} {to_curr}")
            elif to_curr == "RUB":
                # Показываем обратный курс
                self.rate_info.config(text=f"Курс: 1 {from_curr} = {rate:.4f} RUB")
            else:
                # Показываем кросс-курс между двумя валютами
                cross_rate = result / amount
                self.rate_info.config(text=f"Курс: 1 {from_curr} = {cross_rate:.4f} {to_curr}")
            
            # --- СОХРАНЕНИЕ В ИСТОРИЮ ---
            self.save_to_history(amount, from_curr, result, to_curr)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка конвертации: {str(e)}")
    
    # ===== РАБОТА С ИСТОРИЕЙ =====
    def save_to_history(self, amount, from_curr, result, to_curr):
        """
        Сохраняет одну операцию конвертации в историю.
        Добавляет запись с текущей датой и временем.
        """
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "amount": amount,
            "from_currency": from_curr,
            "result": round(result, 4),
            "to_currency": to_curr
        }
        
        self.history.append(record)
        self.save_history()           # Сохраняем в файл
        self.update_history_table()   # Обновляем таблицу в интерфейсе
        self.status_bar.config(text="💾 Конвертация сохранена в историю")
    
    def save_history(self):
        """Сохраняет список истории в JSON-файл (history.json)."""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения истории: {e}")
    
    def load_history(self):
        """
        Загружает историю из JSON-файла при запуске приложения.
        Если файла нет или он повреждён, возвращает пустой список.
        """
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def load_history_from_file(self):
        """
        Загружает историю из выбранного пользователем JSON-файла.
        Открывает диалог выбора файла.
        """
        filename = filedialog.askopenfilename(
            title="Выберите файл истории",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
                self.update_history_table()
                self.save_history()
                self.status_bar.config(text=f"✅ История загружена из {os.path.basename(filename)}")
                messagebox.showinfo("Успех", f"Загружено {len(self.history)} записей")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить файл: {e}")
    
    def update_history_table(self):
        """
        Обновляет таблицу истории в интерфейсе.
        Показывает последние 50 записей (от новых к старым).
        """
        # Очищаем текущие данные
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Добавляем записи (reversed - чтобы новые записи были сверху)
        for record in reversed(self.history[-50:]):
            self.history_tree.insert("", tk.END, values=(
                record["timestamp"],
                f"{record['amount']:.2f}",
                record["from_currency"],
                record["to_currency"],
                f"{record['result']:.4f}"
            ))
    
    def clear_history(self):
        """Очищает всю историю после подтверждения пользователя."""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.history = []
            self.save_history()
            self.update_history_table()
            self.status_bar.config(text="🗑 История очищена")


# ===== ТОЧКА ВХОДА =====
if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()
