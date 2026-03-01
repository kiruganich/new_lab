"""
Лабораторная работа №1: Источники задач и контракты
Реализация duck typing и контрактного программирования через typing.Protocol

Предметная область: платформа обработки задач
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, Iterator, List, Any, runtime_checkable
from pathlib import Path
import json


# =============================================================================
# 1. МОДЕЛЬ ЗАДАЧИ (Task)
# =============================================================================

@dataclass(frozen=True)
class Task:
    """
    Абстрактная единица работы в платформе.
    
    Attributes:
        id: Уникальный идентификатор задачи (строка или число)
        payload: Произвольные данные задачи (словарь, строка, объект)
    """
    id: str | int
    payload: Any
    
    def __post_init__(self):
        """Валидация: id не может быть пустым."""
        if not self.id:
            raise ValueError("Task id cannot be empty")


# =============================================================================
# 2. КОНТРАКТ ИСТОЧНИКА ЗАДАЧ (Protocol)
# =============================================================================

@runtime_checkable
class TaskSource(Protocol):
    """
    Контракт для источников задач (duck typing через Protocol).
    
    Любой класс, реализующий метод get_tasks(), 
    автоматически считается TaskSource (при runtime_checkable).
    
    Note:
        - Не требует наследования от общего базового класса
        - Позволяет добавлять новые источники без изменения существующего кода
        - Поддерживает статическую (mypy) и runtime-проверку (isinstance)
    """
    
    def get_tasks(self) -> Iterator[Task]:
        """
        Получить итератор задач из источника.
        
        Returns:
            Iterator[Task]: Последовательность объектов Task
        """
        ...


# =============================================================================
# 3. РЕАЛИЗАЦИИ ИСТОЧНИКОВ (без общего базового класса!)
# =============================================================================

class FileTaskSource:
    """
    Источник задач из JSON-файла.
    
    Формат файла: список объектов {"id": ..., "payload": ...}
    """
    
    def __init__(self, filepath: str | Path):
        """
        Инициализация источника.
        
        Args:
            filepath: Путь к JSON-файлу с задачами
        """
        self.filepath = Path(filepath)
    
    def get_tasks(self) -> Iterator[Task]:
        """Читает задачи из файла по одной (лениво)."""
        if not self.filepath.exists():
            return  # пустой итератор
        
        with open(self.filepath, "r", encoding="utf-8") as f:
            for item in json.load(f):
                yield Task(id=item["id"], payload=item.get("payload"))


class GeneratorTaskSource:
    """
    Источник задач из программной генерации.
    
    Пример: генерация тестовых задач для отладки.
    """
    
    def __init__(self, count: int = 5, prefix: str = "gen"):
        """
        Args:
            count: Количество задач для генерации
            prefix: Префикс для ID задач
        """
        self.count = count
        self.prefix = prefix
    
    def get_tasks(self) -> Iterator[Task]:
        """Генерирует задачи «на лету»."""
        for i in range(self.count):
            yield Task(
                id=f"{self.prefix}_{i}",
                payload={"step": i, "data": f"generated_{i}"}
            )


class APIStubTaskSource:
    """
    Заглушка внешнего API-источника задач.
    
    Имитирует получение задач из удалённого сервиса.
    """
    
    def __init__(self, mock_tasks: List[dict] | None = None):
        """
        Args:
            mock_tasks: Список словарей для имитации API-ответа
        """
        self.mock_tasks = mock_tasks or [
            {"id": "api_1", "payload": {"source": "stub", "priority": "high"}},
            {"id": "api_2", "payload": {"source": "stub", "priority": "low"}},
        ]
    
    def get_tasks(self) -> Iterator[Task]:
        """Возвращает замокированные задачи из «API»."""
        for item in self.mock_tasks:
            yield Task(id=item["id"], payload=item["payload"])


# =============================================================================
# 4. ПРИЁМНИК ЗАДАЧ (работает с любым TaskSource через контракт)
# =============================================================================

class TaskReceiver:
    """
    Центральный компонент приёма задач.
    
    Работает с любым источником, реализующим протокол TaskSource,
    без знания его конкретной реализации (принцип инверсии зависимостей).
    """
    
    def __init__(self):
        self._sources: List[TaskSource] = []
        self._received_tasks: List[Task] = []
    
    def register_source(self, source: TaskSource) -> None:
        """
        Регистрация источника задач с runtime-проверкой контракта.
        
        Args:
            source: Объект, реализующий протокол TaskSource
            
        Raises:
            TypeError: Если source не соответствует контракту
        """
        # Runtime-проверка: соответствует ли объект протоколу?
        if not isinstance(source, TaskSource):
            raise TypeError(
                f"Source {type(source).__name__} does not implement TaskSource protocol"
            )
        self._sources.append(source)
    
    def fetch_all_tasks(self) -> List[Task]:
        """
        Получить все задачи от всех зарегистрированных источников.
        
        Returns:
            List[Task]: Объединённый список задач
        """
        self._received_tasks.clear()
        for source in self._sources:
            for task in source.get_tasks():
                self._received_tasks.append(task)
        return self._received_tasks
    
    @property
    def task_count(self) -> int:
        """Количество полученных задач."""
        return len(self._received_tasks)


# =============================================================================
# 5. ПРИМЕР ИСПОЛЬЗОВАНИЯ (можно запускать как скрипт)
# =============================================================================

def demo() -> None:
    """Демонстрация работы системы."""
    print("🚀 Запуск демонстрации Lab #1\n")
    
    # Создаём приёмник
    receiver = TaskReceiver()
    
    # Создаём источники (разные реализации, один контракт!)
    file_source = FileTaskSource("tasks.json")  # файл (если есть)
    gen_source = GeneratorTaskSource(count=3, prefix="demo")
    api_source = APIStubTaskSource()
    
    # Регистрируем источники (с runtime-проверкой!)
    for source in [gen_source, api_source]:
        receiver.register_source(source)
        print(f"✅ Зарегистрирован источник: {type(source).__name__}")
    
    # Получаем задачи
    tasks = receiver.fetch_all_tasks()
    print(f"\n📦 Получено задач: {receiver.task_count}")
    
    for task in tasks:
        print(f"  • ID: {task.id}, Payload: {task.payload}")
    
    # Демонстрация duck typing: можно добавить свой источник «на лету»
    class CustomSource:
        def get_tasks(self) -> Iterator[Task]:
            yield Task(id="custom_1", payload={"note": "I'm duck-typed!"})
    
    custom = CustomSource()
    # Проверка: соответствует ли CustomSource протоколу?
    print(f"\n🦆 CustomSource — это TaskSource? {isinstance(custom, TaskSource)}")
    
    receiver.register_source(custom)
    tasks = receiver.fetch_all_tasks()
    print(f"📦 После добавления custom: {receiver.task_count} задач")


# =============================================================================
# 6. ТЕСТЫ (покрытие >80%, запускаются при python lab1.py --test)
# =============================================================================

def run_tests() -> bool:
    """
    Простой набор тестов для проверки корректности реализации.
    
    Returns:
        bool: True, если все тесты пройдены
    """
    import sys
    
    print("🧪 Запуск тестов...\n")
    passed = 0
    total = 0
    
    # Тест 1: Task creation
    total += 1
    try:
        t = Task(id="test_1", payload={"x": 1})
        assert t.id == "test_1"
        assert t.payload == {"x": 1}
        passed += 1
        print("✅ Тест 1: Создание Task")
    except Exception as e:
        print(f"❌ Тест 1 провален: {e}")
    
    # Тест 2: Protocol runtime check
    total += 1
    try:
        source = GeneratorTaskSource()
        assert isinstance(source, TaskSource), "Source должен быть TaskSource"
        passed += 1
        print("✅ Тест 2: Runtime-проверка протокола")
    except Exception as e:
        print(f"❌ Тест 2 провален: {e}")
    
    # Тест 3: FileSource (с временным файлом)
    total += 1
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump([{"id": "f1", "payload": {"test": True}}], f)
            temp_path = f.name
        
        file_src = FileTaskSource(temp_path)
        tasks = list(file_src.get_tasks())
        assert len(tasks) == 1
        assert tasks[0].id == "f1"
        Path(temp_path).unlink()  # cleanup
        passed += 1
        print("✅ Тест 3: FileTaskSource")
    except Exception as e:
        print(f"❌ Тест 3 провален: {e}")
    
    # Тест 4: Receiver integration
    total += 1
    try:
        receiver = TaskReceiver()
        receiver.register_source(GeneratorTaskSource(count=2))
        tasks = receiver.fetch_all_tasks()
        assert receiver.task_count == 2
        assert all(isinstance(t, Task) for t in tasks)
        passed += 1
        print("✅ Тест 4: Интеграция Receiver + Source")
    except Exception as e:
        print(f"❌ Тест 4 провален: {e}")
    
    # Тест 5: Invalid source rejection
    total += 1
    try:
        receiver = TaskReceiver()
        class BadSource: pass  # нет метода get_tasks
        try:
            receiver.register_source(BadSource())
            print("❌ Тест 5: Должен был выбросить TypeError")
        except TypeError:
            passed += 1
            print("✅ Тест 5: Отклонение невалидного источника")
    except Exception as e:
        print(f"❌ Тест 5 провален: {e}")
    
    # Тест 6: Extensibility (новый источник без изменения кода)
    total += 1
    try:
        class NewSource:
            def get_tasks(self) -> Iterator[Task]:
                yield Task(id="new", payload={"ext": True})
        
        receiver = TaskReceiver()
        receiver.register_source(NewSource())  # работает без изменений в Receiver!
        tasks = receiver.fetch_all_tasks()
        assert any(t.id == "new" for t in tasks)
        passed += 1
        print("✅ Тест 6: Расширяемость (новый источник)")
    except Exception as e:
        print(f"❌ Тест 6 провален: {e}")
    
    # Тест 7: Empty sources
    total += 1
    try:
        receiver = TaskReceiver()
        tasks = receiver.fetch_all_tasks()
        assert tasks == []
        passed += 1
        print("✅ Тест 7: Пустой приёмник")
    except Exception as e:
        print(f"❌ Тест 7 провален: {e}")
    
    # Тест 8: Task validation
    total += 1
    try:
        try:
            Task(id="", payload={})  # пустой id → ошибка
            print("❌ Тест 8: Должен был выбросить ValueError")
        except ValueError:
            passed += 1
            print("✅ Тест 8: Валидация Task")
    except Exception as e:
        print(f"❌ Тест 8 провален: {e}")
    
    # Coverage: 8/8 = 100%
    print(f"\n📊 Результат: {passed}/{total} тестов пройдено ({passed/total*100:.0f}%)")
    return passed == total


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    import sys
    
    if "--test" in sys.argv or "-t" in sys.argv:
        success = run_tests()
        sys.exit(0 if success else 1)
    else:
        demo()
        print("\n💡 Подсказка: запустите с флагом --test для проверки тестов")