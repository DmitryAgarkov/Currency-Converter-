import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import os
from datetime import datetime

# Конфигурация
API_KEY = "ВАШ_API_КЛЮЧ"  # Замените на ваш ключ с https://app.exchangerate-api.com/sign-up
API_URL = "https://v6.exchangerate-api.com/v6"

# Список популярных валют
CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CNY", "CHF", "CAD", "AUD", "RUB", "TRY", "INR", "BRL"]

class CurrencyConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter - Конвертер валют")
        self.root.geometry("750x550")
        self.root.resizable(False, False)
        
        # Загрузка истории
        self.history_file = "history.json"
        self.history = self.load_history()
        
        # Курсы валют
        self.rates = {}
        
        # Создание интерфейса
        self.setup_ui()
        
        # Загрузка курсов при старте
        self.fetch_rates()
    
    def setup_ui(self):
        """Создание интерфейса приложения"""
        # Основной контейнер
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок
        title = ttk.Label(main_frame, text="💱 Конвертер валют", font=("Arial", 18, "bold"))
        title.grid(row=0, column=0, columnspan=4, pady=10)
        
        # === Блок конвертации ===
        # Из какой валюты
        ttk.Label(main_frame, text="Из валюты:", font=("Arial", 11)).grid(row=1, column=0, sticky=tk.W, pady=8)
        self.from_currency = ttk.Combobox(main_frame, values=CURRENCIES, font=("Arial", 11), 
                                          state="readonly", width=10)
        self.from_currency.set("RUB")
        self.from_currency.grid(row=1, column=1, padx=5, pady=8)
        
        # Сумма
        ttk.Label(main_frame, text="Сумма:", font=("Arial", 11)).grid(row=2, column=0, sticky=tk.W, pady=8)
        self.amount_entry = ttk.Entry(main_frame, font=("Arial", 11), width=20)
        self.amount_entry.grid(row=2, column=1, padx=5, pady=8)
        
        # В какую валюту
        ttk.Label(main_frame, text="В валюту:", font=("Arial", 11)).grid(row=3, column=0, sticky=tk.W, pady=8)
        self.to_currency = ttk.Combobox(main_frame, values=CURRENCIES, font=("Arial", 11),
                                        state="readonly", width=10)
        self.to_currency.set("USD")
        self.to_currency.grid(row=3, column=1, padx=5, pady=8)
        
        # Кнопка конвертации
        self.convert_btn = ttk.Button(main_frame, text="🔄 Конвертировать", command=self.convert)
        self.convert_btn.grid(row=4, column=0, columnspan=2, pady=15)
        
        # Результат
        self.result_label = ttk.Label(main_frame, text="", font=("Arial", 14, "bold"), foreground="green")
        self.result_label.grid(row=5, column=0, columnspan=2, pady=5)
        
        # Информация о курсе
        self.rate_info = ttk.Label(main_frame, text="", font=("Arial", 9), foreground="gray")
        self.rate_info.grid(row=6, column=0, columnspan=2, pady=5)
        
        # === Таблица истории ===
        history_frame = ttk.LabelFrame(main_frame, text="📜 История конвертаций", padding="10")
        history_frame.grid(row=1, column=2, rowspan=7, padx=20, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Создание таблицы
        columns = ("Дата", "Сумма", "Из", "В", "Результат")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=15)
        
        # Настройка колонок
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
        
        # Скроллбар
        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Кнопка загрузки истории
        load_btn = ttk.Button(main_frame, text="📂 Загрузить историю", command=self.load_history_from_file)
        load_btn.grid(row=7, column=0, padx=5, pady=5)
        
        # Кнопка очистки истории
        clear_btn = ttk.Button(main_frame, text="🗑 Очистить историю", command=self.clear_history)
        clear_btn.grid(row=7, column=1, padx=5, pady=5)
        
        # Статус бар
        self.status_bar = ttk.Label(self.root, text="✅ Готов к работе", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Обновление таблицы
        self.update_history_table()
    
    def fetch_rates(self):
        """Получение курсов валют из API"""
        if API_KEY == "ВАШ_API_КЛЮЧ":
            self.status_bar.config(text="⚠️ Введите API ключ в коде программы")
            messagebox.showwarning("API Key Required", 
                "Пожалуйста, получите бесплатный API ключ на exchangerate-api.com\n"
                "и замените 'ВАШ_API_КЛЮЧ' в коде на ваш ключ.\n\n"
                "Пока будут использоваться демо-курсы.")
            self.use_demo_rates()
            return
        
        try:
            self.status_bar.config(text="📡 Загрузка курсов валют...")
            self.root.update()
            
            response = requests.get(f"{API_URL}/{API_KEY}/latest/RUB", timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("result") == "success":
                self.rates = data["conversion_rates"]
                self.status_bar.config(text=f"✅ Курсы обновлены: {datetime.now().strftime('%H:%M:%S')}")
                messagebox.showinfo("Успех", "Курсы валют успешно загружены!")
            else:
                self.use_demo_rates()
                
        except requests.exceptions.RequestException as e:
            self.status_bar.config(text=f"❌ Ошибка API: {str(e)[:40]}")
            self.use_demo_rates()
    
    def use_demo_rates(self):
        """Демо-режим с фиксированными курсами"""
        self.rates = {
            "USD": 0.0108, "EUR": 0.0099, "GBP": 0.0085,
            "JPY": 1.52, "CNY": 0.077, "CHF": 0.0096,
            "CAD": 0.0145, "AUD": 0.0159, "RUB": 1.0,
            "TRY": 0.29, "INR": 0.90, "BRL": 0.055
        }
        self.status_bar.config(text="⚠️ Демо-режим: используются фиксированные курсы")
    
    def convert(self):
        """Конвертация валюты с проверкой ввода"""
        # Проверка корректности ввода
        amount_str = self.amount_entry.get().strip()
        
        if not amount_str:
            messagebox.showerror("Ошибка", "Введите сумму для конвертации")
            return
        
        try:
            amount = float(amount_str)
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод. Введите число (например: 100 или 50.5)")
            return
        
        # Проверка: сумма должна быть положительным числом
        if amount <= 0:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом")
            return
        
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        
        # Проверка наличия курсов
        if not self.rates:
            messagebox.showerror("Ошибка", "Курсы валют не загружены")
            return
        
        # Вычисление результата
        try:
            if from_curr == "RUB":
                rate = self.rates.get(to_curr, 1)
                result = amount * rate
            elif to_curr == "RUB":
                rate = 1 / self.rates.get(from_curr, 1)
                result = amount * rate
            else:
                # Конвертация через RUB
                rate_in_rub = 1 / self.rates.get(from_curr, 1)
                result_in_rub = amount * rate_in_rub
                rate_to_target = self.rates.get(to_curr, 1)
                result = result_in_rub * rate_to_target
            
            # Отображение результата
            self.result_label.config(text=f"{result:.4f} {to_curr}")
            
            # Информация о курсе
            if from_curr == "RUB":
                self.rate_info.config(text=f"Курс: 1 RUB = {rate:.4f} {to_curr}")
            elif to_curr == "RUB":
                self.rate_info.config(text=f"Курс: 1 {from_curr} = {rate:.4f} RUB")
            else:
                self.rate_info.config(text=f"Курс: 1 {from_curr} = {(result/amount):.4f} {to_curr}")
            
            # Сохранение в историю
            self.save_to_history(amount, from_curr, result, to_curr)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка конвертации: {str(e)}")
    
    def save_to_history(self, amount, from_curr, result, to_curr):
        """Сохранение конвертации в историю"""
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "amount": amount,
            "from_currency": from_curr,
            "result": round(result, 4),
            "to_currency": to_curr
        }
        
        self.history.append(record)
        self.save_history()
        self.update_history_table()
        self.status_bar.config(text="💾 Конвертация сохранена в историю")
    
    def save_history(self):
        """Сохранение истории в JSON файл"""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения истории: {e}")
    
    def load_history(self):
        """Загрузка истории из JSON файла"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def load_history_from_file(self):
        """Загрузка истории из выбранного JSON файла"""
        from tkinter import filedialog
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
        """Обновление таблицы истории"""
        # Очистка таблицы
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Добавление записей (показываем последние 50)
        for record in reversed(self.history[-50:]):
            self.history_tree.insert("", tk.END, values=(
                record["timestamp"],
                f"{record['amount']:.2f}",
                record["from_currency"],
                record["to_currency"],
                f"{record['result']:.4f}"
            ))
    
    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.history = []
            self.save_history()
            self.update_history_table()
            self.status_bar.config(text="🗑 История очищена")

# Запуск приложения
if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()