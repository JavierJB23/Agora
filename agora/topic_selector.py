"""Single-topic assignment without coupling sort order to stored question links."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLineEdit
from .controls import order_combo
from .list_order import sort_records
from .progress import matches
from .progress_ui import text, action

class TopicSelector(QDialog):
    def __init__(self,parent,topics,selected=None,question=''):
        super().__init__(parent)
        self.setWindowTitle('Asignar tema'); self.resize(650,480)
        self.topics=list(topics); self.selected_id=selected
        root=QVBoxLayout(self); root.addWidget(text('Selecciona el tema de la pregunta '+question,'heading'))
        bar=QHBoxLayout(); self.query=QLineEdit(); self.query.setPlaceholderText('Buscar tema…')
        self.query.setClearButtonEnabled(True); bar.addWidget(self.query,1); bar.addWidget(text('Ordenar por'))
        self.sort=order_combo('number',topics=True,changed=self.fill); bar.addWidget(self.sort); root.addLayout(bar)
        self.items=QListWidget(); self.items.setWordWrap(True); self.items.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); root.addWidget(self.items,1)
        self.query.textChanged.connect(self.fill); self.items.currentItemChanged.connect(self.select)
        row=QHBoxLayout(); row.addWidget(action('Cancelar',self.reject)); row.addStretch()
        self.confirm=action('Asignar tema',self.apply,'primary'); row.addWidget(self.confirm); root.addLayout(row)
        self.items.itemDoubleClicked.connect(lambda *_: self.apply()); self.fill()
    def fill(self,*_):
        previous=self.selected_id
        blocked=self.items.blockSignals(True)
        try:
            self.items.clear()
            for t in sort_records(self.topics,self.sort.currentData(),lambda t:t['name'],lambda t:t.get('created')):
                if not matches(self.query.text(),t['name'],t.get('number',''),t.get('category','')): continue
                title=(f"Tema {t['number']} · " if t.get('number') and not t['name'].casefold().startswith('tema '+t['number'].casefold()) else '')+t['name']
                if t.get('category'): title+=' · '+t['category']
                item=QListWidgetItem(title); item.setData(Qt.ItemDataRole.UserRole,t['id']); self.items.addItem(item)
                if t['id']==previous: self.items.setCurrentItem(item)
        finally: self.items.blockSignals(blocked)
        self.confirm.setEnabled(self.items.currentItem() is not None)
    def select(self,current,previous):
        if current: self.selected_id=current.data(Qt.ItemDataRole.UserRole)
        self.confirm.setEnabled(current is not None)
    def apply(self):
        item=self.items.currentItem()
        if item:
            self.selected_id=item.data(Qt.ItemDataRole.UserRole); self.accept()
