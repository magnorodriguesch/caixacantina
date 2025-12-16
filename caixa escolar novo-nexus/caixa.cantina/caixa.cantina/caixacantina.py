# -*- coding: utf-8 -*-
"""
Sistema NEXUS - Caixa para Cantina
Versão PyQt com interface moderna e elegante
"""

import sys
import json
import os
import datetime
import unicodedata
from collections import defaultdict
import locale
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Configuração de Locale
try:
    locale.setlocale(locale.LC_TIME, 'pt_PT.UTF-8')
except locale.Error:
    try:
        locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
    except locale.Error:
        print("Aviso: Locale pt_PT ou pt_BR não encontrado. Usando o padrão do sistema.")

# Constantes
ARQUIVO_DADOS = "dados_cantina.json"
INTERVALO_SALVAR = 300000  # 5 minutos em milissegundos

def normalizar_texto(texto):
    """Remove acentos e converte para minúsculas para facilitar a busca."""
    if not isinstance(texto, str):
        return ""
    texto_normalizado = unicodedata.normalize('NFD', texto)
    texto_sem_acento = ''.join(c for c in texto_normalizado if unicodedata.category(c) != 'Mn').lower()
    return texto_sem_acento

class ModernButton(QPushButton):
    """Botão customizado com estilo moderno"""
    def __init__(self, text, color="#2196F3", hover_color="#1976D2", *args, **kwargs):
        super().__init__(text, *args, **kwargs)
        self.color = color
        self.hover_color = hover_color
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
                min-height: 20px;
                transition: background-color 0.3s ease;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
            QPushButton:pressed {{
                background-color: {color};
            }}
        """)

class ModernCard(QFrame):
    """Card moderno para exibir informações"""
    def __init__(self, title, value, color="#2196F3", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFrameStyle(QFrame.Box)
        self.setObjectName("ModernCard")
        self.setStyleSheet(f"""
            QFrame#ModernCard {{
                background-color: white;
                border: 2px solid {color};
                border-radius: 12px;
                padding: 16px;
                margin: 8px;
                box-shadow: 0px 4px 10px rgba(0, 0, 0, 0.1);
            }}
        """)
        
        layout = QVBoxLayout()
        
        title_label = QLabel(title)
        title_label.setObjectName("title_label")
        title_label.setStyleSheet(f"color: {color}; font-size: 14px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        
        value_label = QLabel(value)
        value_label.setObjectName("value_label")
        value_label.setStyleSheet("color: #333; font-size: 24px; font-weight: bold;")
        value_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        self.setLayout(layout)

class ChartWidget(QWidget):
    """Widget para exibir gráficos matplotlib"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 5), facecolor='white')
        self.canvas = FigureCanvas(self.figure)
        
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

class NexusApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.vendas_gerais = defaultdict(list)
        self.fiados = defaultdict(list)
        self.metas = {
            "diaria": 100.0,
            "semanal": 700.0,
            "mensal": 3000.0
        }
        self.caixa = {
            "aberto": False,
            "suprimento_inicial": 0.0,
            "data_abertura": None
        }
        self.tema_escuro = False
        self.colors = {
            'primary': '#388E3C',
            'secondary': '#2E7D32',
            'background': '#212121',
            'sidebar': '#292929',
            'text': '#B0BEC5',
            'border': '#616161',
            'card': '#292929',
            'success': '#388E3C',
            'warning': '#FF9800',
            'danger': '#F44336'
        }
        self.vendas_dia_label = None
        self.meta_diaria_label = None
        self.meta_semanal_label = None
        self.total_fiados_label = None
        self.produtos = {}
        
        # Timer para salvamento automático
        self.save_timer = QTimer()
        self.save_timer.timeout.connect(self.salvar_dados)
        self.save_timer.start(INTERVALO_SALVAR)
        
        self.carregar_dados()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("NEXUS - Sistema de Caixa")
        self.setGeometry(100, 100, 1400, 900)
        self.setMinimumSize(1200, 700)
        
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Menu lateral
        self.create_sidebar()
        main_layout.addWidget(self.sidebar, 0)
        
        # Área de conteúdo
        self.content_area = QStackedWidget()
        self.content_area.setStyleSheet("""
            QStackedWidget {
                background-color: white;
                border-radius: 12px;
                margin: 8px;
            }
        """)
        main_layout.addWidget(self.content_area, 1)
        
        # Criar todas as páginas
        self.create_pages()
        
        # Mostrar dashboard inicialmente
        self.show_dashboard()
        
        # Configurar atalhos de teclado
        self.setup_shortcuts()
        
    def create_sidebar(self):
        sidebar = QWidget()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colors['sidebar']};
                border-right: 2px solid {self.colors['border']};
            }}
        """)
        
        layout = QVBoxLayout(sidebar)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 20, 15, 20)
        
        # Logo/Título
        title = QLabel("NEXUS")
        title.setStyleSheet(f"""
            QLabel {{
                font-size: 24px;
                font-weight: bold;
                color: {self.colors['primary']};
                padding: 10px;
                text-align: center;
            }}
        """)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Botão de tema
        self.btn_tema = ModernButton("🌙 Tema Escuro", "#6C757D", hover_color="#5a6268")
        self.btn_tema.clicked.connect(self.toggle_tema)
        layout.addWidget(self.btn_tema)
        
        # Botão de status do caixa
        self.btn_status_caixa = ModernButton(
            "🔓 Abrir Caixa" if not self.caixa["aberto"] else "🔒 Fechar Caixa",
            "#4CAF50" if not self.caixa["aberto"] else "#F44336",
            hover_color="#388E3C" if not self.caixa["aberto"] else "#D32F2F"
        )
        self.btn_status_caixa.clicked.connect(self.toggle_status_caixa)
        layout.addWidget(self.btn_status_caixa)
        
        if self.caixa["aberto"]:
            self.btn_fechar_resetar = ModernButton("🔄 Fechar e Resetar", "#FF5722", hover_color="#E64A19")
            self.btn_fechar_resetar.clicked.connect(self.fechar_caixa_resetar)
            layout.addWidget(self.btn_fechar_resetar)
        
        layout.addSpacing(16)
        
        self.create_sidebar_buttons(layout)
        
        layout.addStretch()
        
        self.sidebar = sidebar
    
    def create_sidebar_buttons(self, layout):
        """Cria os botões de navegação na barra lateral."""
        self.nav_buttons = [
            ModernButton("📊 Dashboard (F2)", "#2196F3", hover_color="#1976D2"),
            ModernButton("🛒 Lançar Pedido (F3)", "#2196F3", hover_color="#1976D2"),
            ModernButton("💳 Fiados (F4)", "#2196F3", hover_color="#1976D2"),
            ModernButton("➕ Cadastrar Produtos (F5)", "#2196F3", hover_color="#1976D2"),
            ModernButton("📈 Histórico de Vendas (F6)", "#2196F3", hover_color="#1976D2"),
            ModernButton("📦 Gerenciar Estoque (F7)", "#2196F3", hover_color="#1976D2"),
            ModernButton("📖 Manual de Uso (F8)", "#2196F3", hover_color="#1976D2"),
        ]
        
        self.nav_buttons[0].clicked.connect(self.show_dashboard)
        self.nav_buttons[1].clicked.connect(self.show_adicionar_pedido)
        self.nav_buttons[2].clicked.connect(self.show_fiado)
        self.nav_buttons[3].clicked.connect(self.show_adicionar_item_estoque)
        self.nav_buttons[4].clicked.connect(self.show_vendas)
        self.nav_buttons[5].clicked.connect(self.show_estoque)
        self.nav_buttons[6].clicked.connect(self.show_manual_uso)
        
        for btn in self.nav_buttons:
            layout.addWidget(btn)

    def create_pages(self):
        self.dashboard_page = self.create_dashboard_page()
        self.content_area.addWidget(self.dashboard_page)
        
        self.pedido_page = self.create_pedido_page()
        self.content_area.addWidget(self.pedido_page)
        
        self.fiado_page = self.create_fiado_page()
        self.content_area.addWidget(self.fiado_page)
        
        self.cadastro_page = self.create_cadastro_page()
        self.content_area.addWidget(self.cadastro_page)
        
        self.vendas_page = self.create_vendas_page()
        self.content_area.addWidget(self.vendas_page)
        
        self.estoque_page = self.create_estoque_page()
        self.content_area.addWidget(self.estoque_page)
        
        self.manual_page = self.create_manual_page()
        self.content_area.addWidget(self.manual_page)

    def create_info_card(self, title, value, color):
        """Cria e retorna um ModernCard com título, valor e cor."""
        return ModernCard(title, value, color)
        
    def create_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📊 Dashboard")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        cards_layout = QHBoxLayout()
        
        data_hoje_str = datetime.datetime.now().strftime("%Y-%m-%d")
        vendas_do_dia = self.vendas_gerais.get(data_hoje_str, [])
        total_vendas_dia = sum(venda["total"] for venda in vendas_do_dia if venda.get("metodo_pagamento") != "Suprimento")
        
        data_inicio_semana = datetime.datetime.now() - datetime.timedelta(days=datetime.datetime.now().weekday())
        total_vendas_semana = 0
        for i in range(7):
            data_dia = (data_inicio_semana + datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            vendas_dia = self.vendas_gerais.get(data_dia, [])
            total_vendas_semana += sum(venda["total"] for venda in vendas_dia if venda.get("metodo_pagamento") != "Suprimento")
        
        total_fiados = sum(sum(d['total'] for d in dividas) for dividas in self.fiados.values())

        card1 = self.create_info_card("Vendas do Dia", f"R$ {total_vendas_dia:.2f}", "#4CAF50")
        self.vendas_dia_label = card1.findChild(QLabel, "value_label")
        cards_layout.addWidget(card1)
        
        card2 = self.create_info_card("Meta Diária", f"R$ {self.metas['diaria']:.2f}", "#2196F3")
        self.meta_diaria_label = card2.findChild(QLabel, "value_label")
        cards_layout.addWidget(card2)
        
        card3 = self.create_info_card("Meta Semanal", f"R$ {self.metas['semanal']:.2f}", "#FF9800")
        self.meta_semanal_label = card3.findChild(QLabel, "value_label")
        cards_layout.addWidget(card3)
        
        card4 = self.create_info_card("Total Fiados", f"R$ {total_fiados:.2f}", "#F44336")
        self.total_fiados_label = card4.findChild(QLabel, "value_label")
        cards_layout.addWidget(card4)
        
        cards_layout.addWidget(ModernCard("Produtos", str(len(self.produtos)), "#2196F3"))
        
        layout.addLayout(cards_layout)
        
        top5_layout = QHBoxLayout()
        
        self.chart_widget = ChartWidget()
        self.update_dashboard_chart()
        top5_layout.addWidget(self.chart_widget, 2)
        
        top5_widget = QWidget()
        top5_widget.setMaximumWidth(300)
        top5_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 12px;
                padding: 16px;
                margin: 8px;
            }
        """)
        
        top5_layout_inner = QVBoxLayout()
        top5_layout_inner.setSpacing(5)
        top5_title = QLabel("🏆 Top 5 Produtos")
        top5_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #1976D2; margin-bottom: 5px;")
        top5_layout_inner.addWidget(top5_title)
        
        self.top5_table = QTableWidget()
        self.top5_table.setColumnCount(2)
        self.top5_table.setHorizontalHeaderLabels(["Produto", "Vendas"])
        self.top5_table.setMaximumHeight(150)
        self.top5_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ddd;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 12px;
            }
        """)
        self.update_top5_produtos()
        top5_layout_inner.addWidget(self.top5_table)
        
        top5_widget.setLayout(top5_layout_inner)
        top5_layout.addWidget(top5_widget, 1)
        
        layout.addLayout(top5_layout)
        
        meta_layout = QHBoxLayout()
        btn_meta_diaria = ModernButton("Definir Meta Diária", "#FF9800", hover_color="#E68A00")
        btn_meta_diaria.clicked.connect(self.definir_meta_diaria)
        btn_meta_semanal = ModernButton("Definir Meta Semanal", "#FF9800", hover_color="#E68A00")
        btn_meta_semanal.clicked.connect(self.definir_meta_semanal)
        
        meta_layout.addWidget(btn_meta_diaria)
        meta_layout.addWidget(btn_meta_semanal)
        meta_layout.addStretch()
        layout.addLayout(meta_layout)
        
        fechar_caixa_btn = ModernButton("🔒 Fechar Caixa", "#F44336", hover_color="#D32F2F")
        fechar_caixa_btn.clicked.connect(self.fechar_caixa)
        layout.addWidget(fechar_caixa_btn)
        
        page.setLayout(layout)
        self.update_dashboard()
        return page
        
    def update_dashboard_chart(self):
        self.chart_widget.figure.clear()
        ax = self.chart_widget.figure.add_subplot(111)
        
        dados_ultimos_7_dias = {}
        hoje = datetime.datetime.now()
        
        for i in range(7):
            data_dia = hoje - datetime.timedelta(days=i)
            data_str = data_dia.strftime("%Y-%m-%d")
            vendas_dia = self.vendas_gerais.get(data_str, [])
            total_dia = sum(venda['total'] for venda in vendas_dia if venda.get("metodo_pagamento") != "Suprimento")
            dados_ultimos_7_dias[data_dia.strftime("%d/%m")] = total_dia
        
        dados_ordenados = sorted(dados_ultimos_7_dias.items())
        dias = [item[0] for item in dados_ordenados]
        valores = [item[1] for item in dados_ordenados]
        
        bars = ax.bar(dias, valores, color='#2196F3', alpha=0.8)
        ax.set_title('Vendas dos Últimos 7 Dias', fontsize=16, fontweight='bold')
        ax.set_ylabel('Vendas (R$)')
        ax.axhline(y=self.metas["diaria"], color='red', linestyle='--', alpha=0.7, 
                  label=f'Meta Diária: R${self.metas["diaria"]:.2f}')
        ax.legend()
        
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'R${height:.0f}', ha='center', va='bottom')
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        self.chart_widget.canvas.draw()
        
    def create_pedido_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("🛒 Lançamento de Pedido")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        form_layout = QFormLayout()
        
        produto_layout = QHBoxLayout()
        self.produto_input = QLineEdit()
        self.produto_input.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #2196F3;
            }
        """)
        self.produto_input.setPlaceholderText("Digite o código ou nome do produto...")
        self.produto_input.returnPressed.connect(self.on_produto_enter_pressed)
        self.produto_input.textChanged.connect(self.buscar_produto_input)
        produto_layout.addWidget(self.produto_input)
        
        self.btn_selecionar_produto = ModernButton("Adicionar Produto", "#2196F3", hover_color="#1976D2")
        self.btn_selecionar_produto.setFixedSize(150, 40)
        self.btn_selecionar_produto.clicked.connect(self.mostrar_lista_produtos)
        produto_layout.addWidget(self.btn_selecionar_produto)
        
        form_layout.addRow("Produto:", produto_layout)
        
        self.quantidade_input = QSpinBox()
        self.quantidade_input.setMinimum(1)
        self.quantidade_input.setValue(1)
        self.quantidade_input.setStyleSheet("""
            QSpinBox {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        form_layout.addRow("Quantidade:", self.quantidade_input)
        
        self.observacao_input = QTextEdit()
        self.observacao_input.setMaximumHeight(100)
        self.observacao_input.setStyleSheet("""
            QTextEdit {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        self.observacao_input.setPlaceholderText("Observações (opcional)...")
        form_layout.addRow("Observações:", self.observacao_input)
        
        layout.addLayout(form_layout)
        
        payment_label = QLabel("Forma de Pagamento:")
        payment_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-top: 20px;")
        layout.addWidget(payment_label)
        
        payment_layout = QGridLayout()
        
        btn_dinheiro = ModernButton("💵 Dinheiro", "#4CAF50", hover_color="#388E3C")
        btn_dinheiro.clicked.connect(lambda: self.finalizar_pedido({"Dinheiro": self.calcular_total_pedido()}))
        payment_layout.addWidget(btn_dinheiro, 0, 0)
        
        btn_pix = ModernButton("📱 Pix", "#2196F3", hover_color="#1976D2")
        btn_pix.clicked.connect(lambda: self.finalizar_pedido({"Pix": self.calcular_total_pedido()}))
        payment_layout.addWidget(btn_pix, 0, 1)
        
        btn_cartao = ModernButton("💳 Cartão", "#9C27B0", hover_color="#7B1FA2")
        btn_cartao.clicked.connect(self.selecionar_cartao)
        payment_layout.addWidget(btn_cartao, 1, 0)
        
        btn_fiado = ModernButton("📝 Fiado", "#F44336", hover_color="#D32F2F")
        btn_fiado.clicked.connect(self.pedir_nome_fiado)
        payment_layout.addWidget(btn_fiado, 1, 1)
        
        btn_dividir = ModernButton("🔄 Dividir Pagamento", "#FF9800", hover_color="#E68A00")
        btn_dividir.clicked.connect(self.dividir_pagamento)
        payment_layout.addWidget(btn_dividir, 2, 0, 1, 2)
        
        layout.addLayout(payment_layout)
        layout.addStretch()
        
        page.setLayout(layout)
        return page
        
    def create_fiado_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("💳 Gerenciamento de Fiados")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        self.fiado_table = QTableWidget()
        self.fiado_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ddd;
                background-color: white;
                alternate-background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 8px;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
            }
        """)
        self.fiado_table.setAlternatingRowColors(True)
        self.fiado_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.fiado_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.fiado_table.customContextMenuRequested.connect(self.show_fiado_context_menu)
        self.update_fiado_table()
        layout.addWidget(self.fiado_table)
        
        btn_layout = QHBoxLayout()
        btn_pagar = ModernButton("✅ Marcar como Pago", "#4CAF50", hover_color="#388E3C")
        btn_pagar.clicked.connect(self.pagar_divida)
        
        btn_layout.addWidget(btn_pagar)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        page.setLayout(layout)
        return page
        
    def create_cadastro_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("➕ Cadastro de Produtos")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        form_widget = QWidget()
        form_widget.setMaximumWidth(500)
        form_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0px 4px 10px rgba(0, 0, 0, 0.1);
            }
        """)
        
        form_layout = QFormLayout()
        
        self.nome_input = QLineEdit()
        self.nome_input.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #2196F3;
            }
        """)
        form_layout.addRow("Nome do Produto:", self.nome_input)
        
        self.preco_input = QDoubleSpinBox()
        self.preco_input.setDecimals(2)
        self.preco_input.setMaximum(999.99)
        self.preco_input.setMinimum(0.01)
        self.preco_input.setValue(0.01)
        self.preco_input.setStyleSheet("""
            QDoubleSpinBox {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        form_layout.addRow("Preço (R$):", self.preco_input)
        
        self.estoque_input = QSpinBox()
        self.estoque_input.setMaximum(9999)
        self.estoque_input.setValue(0)
        self.estoque_input.setStyleSheet("""
            QSpinBox {
                padding: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        form_layout.addRow("Quantidade:", self.estoque_input)
        
        btn_adicionar = ModernButton("➕ Adicionar Produto", "#4CAF50", hover_color="#388E3C")
        btn_adicionar.clicked.connect(self.adicionar_produto)
        form_layout.addRow("", btn_adicionar)
        
        form_widget.setLayout(form_layout)
        
        center_layout = QHBoxLayout()
        center_layout.addStretch()
        center_layout.addWidget(form_widget)
        center_layout.addStretch()
        
        layout.addLayout(center_layout)
        layout.addStretch()
        
        page.setLayout(layout)
        return page
        
    def create_vendas_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📈 Histórico de Vendas")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        self.vendas_table = QTableWidget()
        self.vendas_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ddd;
                background-color: white;
                alternate-background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 8px;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
            }
        """)
        self.vendas_table.setAlternatingRowColors(True)
        self.vendas_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.vendas_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.vendas_table.customContextMenuRequested.connect(self.show_vendas_context_menu)
        self.update_vendas_table()
        layout.addWidget(self.vendas_table)
        
        page.setLayout(layout)
        return page
        
    def create_estoque_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📦 Gerenciar Estoque")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        self.estoque_table = QTableWidget()
        self.estoque_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ddd;
                background-color: white;
                alternate-background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 8px;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
            }
        """)
        self.estoque_table.setAlternatingRowColors(True)
        self.estoque_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.estoque_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.estoque_table.customContextMenuRequested.connect(self.show_estoque_context_menu)
        self.update_estoque_table()
        layout.addWidget(self.estoque_table)
        
        update_layout = QHBoxLayout()
        
        self.produto_update_input = QLineEdit()
        self.produto_update_input.setPlaceholderText("Código ou nome do produto...")
        self.produto_update_input.textChanged.connect(self.buscar_produto_update_input)
        update_layout.addWidget(self.produto_update_input)
        
        self.estoque_update_input = QSpinBox()
        self.estoque_update_input.setMaximum(9999)
        update_layout.addWidget(self.estoque_update_input)
        
        btn_update = ModernButton("Atualizar", "#2196F3", hover_color="#1976D2")
        btn_update.clicked.connect(self.atualizar_estoque_rapido)
        update_layout.addWidget(btn_update)
        
        layout.addLayout(update_layout)
        
        page.setLayout(layout)
        return page
        
    def create_manual_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📖 Manual de Uso")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #1976D2; padding: 20px;")
        layout.addWidget(title)
        
        manual_text = QTextEdit()
        manual_text.setReadOnly(True)
        manual_text.setStyleSheet("""
            QTextEdit {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 20px;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        
        manual_content = """
<h2 style="color: #1976D2;">🎯 NEXUS - Sistema de Caixa para Cantina</h2>

<p>Bem-vindo ao NEXUS, o seu sistema de gerenciamento de caixa e estoque para cantinas escolares. Esta ferramenta foi projetada para ser intuitiva, eficiente e moderna, facilitando as operações diárias de venda e controle.</p>

<h3 style="color: #4CAF50;">📊 1. DASHBOARD (F2)</h3>
<p>
    Esta é a sua tela inicial e o centro de controle do sistema. Aqui você pode:<br>
    •  Visualizar as vendas totais do dia e da semana em tempo real.<br>
    •  Acompanhar seu progresso em relação às metas diárias e semanais que você pode definir.<br>
    •  Ver o total de dívidas registradas no "fiado".<br>
    •  Analisar um gráfico de barras das vendas dos últimos 7 dias.<br>
    •  Identificar rapidamente os 5 produtos mais vendidos, o que pode ajudar no controle de estoque e planejamento de compras.
</p>

<h3 style="color: #4CAF50;">🛒 2. LANÇAMENTO DE PEDIDO (F3)</h3>
<p>
    A tela mais importante para o dia a dia. Use-a para registrar cada venda:<br>
    •  Basta digitar o nome ou o código do produto para encontrá-lo (a busca é inteligente!).<br>
    •  Ajuste a quantidade e adicione observações, se necessário.<br>
    •  Selecione a forma de pagamento (Dinheiro, Pix, Cartão) ou registre a venda como "Fiado".<br>
    •  O sistema avisa se o estoque estiver baixo e finaliza a venda com um clique.
</p>

<h3 style="color: #4CAF50;">💳 3. FIADOS (F4)</h3>
<p>
    Gerencie as dívidas de forma organizada e transparente:<br>
    •  Veja uma lista de todos os clientes com dívidas pendentes.<br>
    •  O sistema mostra o valor total de cada dívida, a data do último lançamento e as observações.<br>
    •  Use o botão "Marcar como Pago" para registrar a quitação de uma dívida.
</p>

<h3 style="color: #4CAF50;">➕ 4. CADASTRO DE PRODUTOS (F5)</h3>
<p>
    Antes de começar a vender, você precisa cadastrar seus produtos. Nesta tela você pode:<br>
    •  Adicionar novos itens ao estoque.<br>
    •  Definir o nome, o preço e a quantidade inicial de cada produto.<br>
    •  O sistema atribui um código único a cada produto automaticamente.
</p>

<h3 style="color: #4CAF50;">📈 5. HISTÓRICO DE VENDAS (F6)</h3>
<p>
    Nunca perca o controle das suas transações. A tela de histórico permite:<br>
    •  Visualizar todas as vendas realizadas, incluindo data, hora, produto, quantidade, preço e forma de pagamento.<br>
    •  Acompanhe o desempenho do seu negócio ao longo do tempo.
</p>

<h3 style="color: #4CAF50;">📦 6. GERENCIAR ESTOQUE (F7)</h3>
<p>
    Mantenha seu inventário sempre em ordem:<br>
    •  Veja a lista completa de todos os produtos cadastrados.<br>
    •  Acompanhe a quantidade disponível em estoque.<br>
    •  Use a ferramenta de "Atualização Rápida" para ajustar o estoque rapidamente sem precisar entrar no cadastro de cada produto.
</p>

<h3 style="color: #FF9800;">⌨️ ATALHOS DE TECLADO</h3>
<p>
    Para agilizar o seu trabalho, use os atalhos:<br>
    <b>F2:</b> Dashboard<br>
    <b>F3:</b> Lançamento de Pedido<br>
    <b>F4:</b> Gerenciar Fiados<br>
    <b>F5:</b> Cadastro de Produtos<br>
    <b>F6:</b> Histórico de Vendas<br>
    <b>F7:</b> Gerenciar Estoque<br>
    <b>F8:</b> Manual de Uso
</p>

<h3 style="color: #F44336;">🔒 CONTROLE DE CAIXA</h3>
<p>
    •  **Abrir Caixa:** Ao iniciar o dia, use o botão na barra lateral para abrir o caixa. Você será solicitado a informar o suprimento inicial.<br>
    •  **Fechar Caixa:** Ao final do dia, feche o caixa. O sistema gerará um relatório detalhado com o total de vendas por forma de pagamento, lucros e o total de dinheiro a ser recolhido.
</p>

        """
        
        manual_text.setHtml(manual_content)
        layout.addWidget(manual_text)
        
        page.setLayout(layout)
        return page
        
    def setup_shortcuts(self):
        shortcuts = [
            (Qt.Key_F2, self.show_dashboard),
            (Qt.Key_F3, self.show_adicionar_pedido),
            (Qt.Key_F4, self.show_fiado),
            (Qt.Key_F5, self.show_adicionar_item_estoque),
            (Qt.Key_F6, self.show_vendas),
            (Qt.Key_F7, self.show_estoque),
            (Qt.Key_F8, self.show_manual_uso),
        ]
        
        for key, callback in shortcuts:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            
    # Métodos de navegação
    def show_dashboard(self):
        self.content_area.setCurrentWidget(self.dashboard_page)
        self.update_dashboard_chart()
        self.update_top5_produtos()
        self.update_dashboard()
        
    def show_adicionar_pedido(self):
        if not self.caixa["aberto"]:
            QMessageBox.warning(self, "Caixa Fechado", "Você deve abrir o caixa para adicionar pedidos.")
            return
        self.content_area.setCurrentWidget(self.pedido_page)
        self.produto_input.setFocus()
        
    def show_fiado(self):
        self.content_area.setCurrentWidget(self.fiado_page)
        self.update_fiado_table()
        
    def show_adicionar_item_estoque(self):
        self.content_area.setCurrentWidget(self.cadastro_page)
        
    def show_vendas(self):
        self.content_area.setCurrentWidget(self.vendas_page)
        self.update_vendas_table()
        
    def show_estoque(self):
        self.content_area.setCurrentWidget(self.estoque_page)
        self.update_estoque_table()
        
    def show_manual_uso(self):
        self.content_area.setCurrentWidget(self.manual_page)
        
    def toggle_tema(self):
        self.tema_escuro = not self.tema_escuro
        if self.tema_escuro:
            self.btn_tema.setText("☀️ Tema Claro")
            self.aplicar_tema_escuro()
        else:
            self.btn_tema.setText("🌙 Tema Escuro")
            self.aplicar_tema_claro()

    def aplicar_tema_escuro(self):
        self.setStyleSheet("""
            QMainWindow, QWidget, QStackedWidget {
                background-color: #2b2b2b;
                color: #f5f5f5;
            }
            QLabel {
                color: #f5f5f5;
            }
            QLineEdit, QSpinBox, QDoubleSpinBox, QTextEdit {
                background-color: #000000;
                color: #f5f5f5;
                border: 1px solid #555;
            }
            QTableWidget {
                background-color: #000000;
                color: #f5f5f5;
                gridline-color: #555;
            }
            QTableWidget::item {
                background-color: #000000;
                color: #f5f5f5;
            }
            QTableWidget::item:alternate {
                background-color: #121212;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
            }
            QFrame#ModernCard {
                background-color: #3c3c3c;
                border: 2px solid #555;
                box-shadow: none;
            }
            QFrame#ModernCard #title_label {
                color: #ADD8E6;
            }
            QFrame#ModernCard #value_label {
                color: white;
            }
            QPushButton {
                background-color: #555;
                color: #f5f5f5;
            }
            QPushButton:hover {
                background-color: #666;
            }
            QTextEdit {
                background-color: #000000;
                border: 1px solid #555;
            }
            QTextEdit a {
                color: #ADD8E6;
            }
        """)
        self.sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: #2b2b2b;
                border-right: 2px solid #555;
            }}
        """)
        self.top5_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #555;
                background-color: #000000;
                border: 1px solid #555;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 12px;
            }
            QTableWidget::item {
                color: #f5f5f5;
            }
            QTableWidget::item:alternate {
                background-color: #454545;
            }
        """)
        self.sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: #2b2b2b;
                border-right: 2px solid #555;
            }}
        """)
        self.top5_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #555;
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 12px;
            }
            QTableWidget::item {
                color: #f5f5f5;
            }
            QTableWidget::item:alternate {
                background-color: #454545;
            }
        """)

    def aplicar_tema_claro(self):
        self.setStyleSheet("""
            QMainWindow, QWidget, QStackedWidget { background-color: #f5f5f5; }
            QLabel { color: #333333; }
            QLineEdit, QSpinBox, QDoubleSpinBox, QTextEdit {
                background-color: white; color: #333333; border: 2px solid #ddd;
            }
            QTableWidget {
                background-color: white; color: #333333; gridline-color: #ddd;
            }
            QHeaderView::section {
                background-color: #2196F3; color: white;
            }
            QFrame#ModernCard { background-color: white; border: 2px solid; }
            QFrame#ModernCard #title_label { color: inherit; }
            QFrame#ModernCard #value_label { color: #333; }
        """)
        self.sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colors['sidebar']};
                border-right: 2px solid {self.colors['border']};
            }}
        """)
        self.top5_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ddd;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 12px;
            }
        """)
        
    def buscar_produto_input(self, texto):
        """Autocompletar o campo de produto enquanto o usuário digita"""
        if not texto:
            return
        
        termo_normalizado = normalizar_texto(texto)
        sugestoes = []
        for codigo, prod in self.produtos.items():
            if termo_normalizado in prod.get("nome_norm", "") or str(codigo) == texto:
                sugestoes.append(prod["nome"])
        
        if sugestoes:
            completer = QCompleter(sugestoes)
            completer.setCaseSensitivity(Qt.CaseInsensitive)
            completer.setFilterMode(Qt.MatchContains)
            self.produto_input.setCompleter(completer)
        else:
            self.produto_input.setCompleter(None)

    def on_produto_enter_pressed(self):
        texto = self.produto_input.text().strip()
        if not texto:
            return
        
        if texto.isdigit():
            codigo = int(texto)
            if codigo in self.produtos:
                self.produto_input.setText(self.produtos[codigo]["nome"])
                self.quantidade_input.setFocus()
                return
        
        for codigo, prod in self.produtos.items():
            if normalizar_texto(texto) == prod.get("nome_norm", ""):
                self.produto_input.setText(prod["nome"])
                self.quantidade_input.setFocus()
                return
            
        QMessageBox.warning(self, "Aviso", f"Produto '{texto}' não encontrado.")


    def mostrar_lista_produtos(self):
        """Abre uma janela de diálogo com a lista de produtos."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Lista de Produtos")
        dialog.setFixedSize(600, 400)
        
        layout = QVBoxLayout()
        dialog.setLayout(layout)
        
        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Código", "Nome", "Preço"])
        
        produtos_ordenados = sorted(self.produtos.items(), key=lambda x: x[1]['estoque'], reverse=True)
        table.setRowCount(len(produtos_ordenados))
        
        for row, (codigo, produto) in enumerate(produtos_ordenados):
            table.setItem(row, 0, QTableWidgetItem(str(codigo)))
            table.setItem(row, 1, QTableWidgetItem(produto["nome"]))
            table.setItem(row, 2, QTableWidgetItem(f"R$ {produto['preco']:.2f}"))
        
        table.resizeColumnsToContents()
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.itemDoubleClicked.connect(lambda item: self.selecionar_produto_da_lista(item, dialog, table))
        
        layout.addWidget(table)
        
        btn_selecionar = ModernButton("Selecionar Produto", "#4CAF50")
        btn_selecionar.clicked.connect(lambda: self.selecionar_produto_da_lista(table.currentItem(), dialog, table))
        layout.addWidget(btn_selecionar)
        
        dialog.exec_()

    def selecionar_produto_da_lista(self, item, dialog, table):
        if item is None:
            QMessageBox.warning(self, "Aviso", "Selecione um produto da lista.")
            return
            
        row = item.row()
        produto_nome = table.item(row, 1).text()
        self.produto_input.setText(produto_nome)
        dialog.accept()

    def calcular_total_pedido(self):
        produto_nome = self.produto_input.text().strip()
        quantidade = self.quantidade_input.value()
        
        if not produto_nome:
            QMessageBox.warning(self, "Erro", "Selecione um produto.")
            return 0
        
        produto_encontrado = None
        for prod in self.produtos.values():
            if prod["nome"] == produto_nome:
                produto_encontrado = prod
                break
        
        if not produto_encontrado:
            QMessageBox.warning(self, "Erro", "Produto não encontrado.")
            return 0
            
        if produto_encontrado["estoque"] < quantidade:
            QMessageBox.warning(self, "Erro", f"Estoque insuficiente. Disponível: {produto_encontrado['estoque']}")
            return 0

        return produto_encontrado["preco"] * quantidade

    def finalizar_pedido(self, pagamentos, nome_cliente=""):
        produto_nome = self.produto_input.text().strip()
        quantidade = self.quantidade_input.value()
        observacao = self.observacao_input.toPlainText().strip()
        
        if not produto_nome:
            return
        
        produto_encontrado = None
        codigo_produto = None
        for codigo, prod in self.produtos.items():
            if prod["nome"] == produto_nome:
                produto_encontrado = prod
                codigo_produto = codigo
                break
        
        if not produto_encontrado:
            return

        if produto_encontrado["estoque"] < quantidade:
            return

        self.produtos[codigo_produto]["estoque"] -= quantidade
        
        agora = datetime.datetime.now()
        
        if "Fiado" in pagamentos:
            total_venda = pagamentos["Fiado"]
            pedido_info = {
                "produto": produto_nome,
                "quantidade": quantidade,
                "preco_unitario": produto_encontrado["preco"],
                "total": total_venda,
                "metodo_pagamento": "Fiado",
                "complemento": observacao,
                "data_hora_str": agora.strftime("%d/%m/%Y %H:%M:%S"),
                "data_hora_obj": agora
            }
            if nome_cliente not in self.fiados:
                self.fiados[nome_cliente] = []
            self.fiados[nome_cliente].append(pedido_info)
            QMessageBox.information(self, "Sucesso", f"Pedido de {quantidade}x {produto_nome} de {nome_cliente} foi registrado no fiado.")
        else:
            data_hoje_str = agora.strftime("%Y-%m-%d")
            if data_hoje_str not in self.vendas_gerais:
                self.vendas_gerais[data_hoje_str] = []
                
            for metodo, valor in pagamentos.items():
                if valor > 0:
                    pedido_info = {
                        "produto": produto_nome,
                        "quantidade": quantidade if len(pagamentos) == 1 else 0, # Se for dividido, a quantidade é 0 nas partes
                        "preco_unitario": 0,
                        "total": valor,
                        "metodo_pagamento": metodo,
                        "complemento": observacao,
                        "data_hora_str": agora.strftime("%d/%m/%Y %H:%M:%S"),
                        "data_hora_obj": agora
                    }
                    self.vendas_gerais[data_hoje_str].append(pedido_info)

            QMessageBox.information(self, "Sucesso", f"Pedido de {quantidade}x {produto_nome} finalizado.\nPagamentos: {', '.join([f'{m}: R${v:.2f}' for m, v in pagamentos.items()])}")
            
        self.produto_input.clear()
        self.quantidade_input.setValue(1)
        self.observacao_input.clear()
        
        self.salvar_dados()
        self.update_dashboard()

    def selecionar_cartao(self):
        total_pedido = self.calcular_total_pedido()
        if total_pedido == 0:
            return
            
        dialog = QDialog(self)
        dialog.setWindowTitle("Método do Cartão")
        dialog.setFixedSize(300, 150)
        
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Escolha a forma de pagamento:"))
        
        btn_debito = ModernButton("Débito", "#2196F3")
        btn_debito.clicked.connect(lambda: [dialog.accept(), self.finalizar_pedido({"Débito": total_pedido})])
        layout.addWidget(btn_debito)
        
        btn_credito = ModernButton("Crédito", "#9C27B0")
        btn_credito.clicked.connect(lambda: [dialog.accept(), self.finalizar_pedido({"Crédito": total_pedido})])
        layout.addWidget(btn_credito)
        
        dialog.setLayout(layout)
        dialog.exec_()

    def pedir_nome_fiado(self):
        total_pedido = self.calcular_total_pedido()
        if total_pedido == 0:
            return
            
        nome, ok = QInputDialog.getText(self, "Nome do Cliente", "Digite o nome do cliente:")
        if ok and nome.strip():
            nome_normalizado = normalizar_texto(nome).capitalize()
            self.finalizar_pedido({"Fiado": total_pedido}, nome_normalizado)

    def dividir_pagamento(self):
        total_pedido = self.calcular_total_pedido()
        if total_pedido == 0:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Dividir Pagamento - Total: R$ {total_pedido:.2f}")
        dialog.setMinimumWidth(400)
        
        main_layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        pagamentos_disponiveis = ["Dinheiro", "Pix", "Cartão de Débito", "Cartão de Crédito", "Fiado"]
        
        pagamentos_campos = {}
        for metodo in pagamentos_disponiveis:
            h_layout = QHBoxLayout()
            spinbox = QDoubleSpinBox()
            spinbox.setDecimals(2)
            spinbox.setMinimum(0.0)
            spinbox.setMaximum(total_pedido)
            spinbox.setSingleStep(0.01)
            spinbox.setStyleSheet("padding: 5px;")
            spinbox.setSpecialValueText("")
            pagamentos_campos[metodo] = spinbox
            
            h_layout.addWidget(spinbox)
            h_layout.addWidget(QLabel(f"({metodo})"))
            form_layout.addRow(f"Valor:", h_layout)
            
        main_layout.addLayout(form_layout)
        
        lbl_restante = QLabel(f"<b>Faltando: R$ {total_pedido:.2f}</b>")
        lbl_restante.setStyleSheet("font-size: 16px; color: #F44336;")
        main_layout.addWidget(lbl_restante)
        
        def update_restante():
            total_inserido = sum(spinbox.value() for spinbox in pagamentos_campos.values())
            restante = total_pedido - total_inserido
            lbl_restante.setText(f"<b>Faltando: R$ {restante:.2f}</b>")
            if abs(restante) < 0.01:
                lbl_restante.setStyleSheet("font-size: 16px; color: #4CAF50;")
            else:
                lbl_restante.setStyleSheet("font-size: 16px; color: #F44336;")
                
        for spinbox in pagamentos_campos.values():
            spinbox.valueChanged.connect(update_restante)
        
        btn_finalizar = ModernButton("Finalizar Pagamento", "#4CAF50")
        def on_finalizar_click():
            total_inserido = sum(spinbox.value() for spinbox in pagamentos_campos.values())
            if abs(total_pedido - total_inserido) > 0.01:
                QMessageBox.warning(dialog, "Erro", f"A soma dos pagamentos não é igual ao total do pedido.\nFaltando: R$ {total_pedido - total_inserido:.2f}")
                return
            
            pagamentos_dict = {}
            nome_fiado = ""
            
            for metodo, spinbox in pagamentos_campos.items():
                if spinbox.value() > 0:
                    if metodo == "Fiado":
                        nome, ok = QInputDialog.getText(dialog, "Nome do Cliente", "Digite o nome do cliente para o fiado:")
                        if ok and nome.strip():
                            nome_fiado = normalizar_texto(nome).capitalize()
                            pagamentos_dict[metodo] = spinbox.value()
                        else:
                            QMessageBox.warning(dialog, "Erro", "Nome do cliente para o fiado é obrigatório.")
                            return
                    else:
                        pagamentos_dict[metodo] = spinbox.value()
            
            self.finalizar_pedido(pagamentos_dict, nome_fiado)
            dialog.accept()
            
        btn_finalizar.clicked.connect(on_finalizar_click)
        
        main_layout.addWidget(btn_finalizar)
        
        dialog.setLayout(main_layout)
        dialog.exec_()
        
    def adicionar_produto(self):
        nome = self.nome_input.text().strip()
        preco = self.preco_input.value()
        estoque = self.estoque_input.value()
        
        if not nome:
            QMessageBox.warning(self, "Erro", "Nome do produto é obrigatório.")
            return
        
        if preco <= 0:
            QMessageBox.warning(self, "Erro", "Preço deve ser maior que zero.")
            return

        novo_codigo = max(self.produtos.keys(), default=0) + 1
        self.produtos[novo_codigo] = {
            "nome": nome,
            "preco": preco,
            "estoque": estoque,
            "nome_norm": normalizar_texto(nome)
        }
        
        QMessageBox.information(self, "Sucesso", f"Produto '{nome}' adicionado com código {novo_codigo}.")
        
        self.nome_input.clear()
        self.preco_input.setValue(0.01)
        self.estoque_input.setValue(0)
        
        self.salvar_dados()
        self.update_estoque_table()

    def update_fiado_table(self):
        self.fiado_table.setColumnCount(4)
        self.fiado_table.setHorizontalHeaderLabels(["Cliente", "Total Dívida", "Data", "Observações"])
        
        fiados_list = []
        for cliente, dividas in self.fiados.items():
            total_cliente = sum(d['total'] for d in dividas)
            data_recente = max(dividas, key=lambda x: x.get('data_hora_obj', datetime.datetime.min))['data_hora_str']
            obs = "; ".join(set(d['complemento'] for d in dividas if d.get('complemento')))
            fiados_list.append([cliente.capitalize(), f"R$ {total_cliente:.2f}", data_recente, obs])
            
        self.fiado_table.setRowCount(len(fiados_list))
        for row, fiado in enumerate(fiados_list):
            for col, value in enumerate(fiado):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col == 1:
                    item.setForeground(QColor("#F44336"))
                self.fiado_table.setItem(row, col, item)
                
        self.fiado_table.resizeColumnsToContents()
        self.fiado_table.horizontalHeader().setStretchLastSection(True)

    def update_vendas_table(self):
        self.vendas_table.setColumnCount(7)
        self.vendas_table.setHorizontalHeaderLabels([
            "Data/Hora", "Produto", "Qtd", "Preço Un.", "Total", "Pagamento", "Obs."
        ])
        
        vendas_list = []
        for vendas_dia in self.vendas_gerais.values():
            for venda in vendas_dia:
                vendas_list.append([
                    venda.get("data_hora_str", ""),
                    venda.get("produto", ""),
                    str(venda.get("quantidade", 0)),
                    f"R$ {venda.get('preco_unitario', 0.0):.2f}",
                    f"R$ {venda.get('total', 0.0):.2f}",
                    venda.get("metodo_pagamento", ""),
                    venda.get("complemento", "")
                ])
        
        vendas_list.sort(key=lambda x: datetime.datetime.strptime(x[0], "%d/%m/%Y %H:%M:%S"), reverse=True)
        
        self.vendas_table.setRowCount(len(vendas_list))
        for row, venda in enumerate(vendas_list):
            for col, value in enumerate(venda):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col == 4:
                    item.setForeground(QColor("#4CAF50"))
                self.vendas_table.setItem(row, col, item)
        
        self.vendas_table.resizeColumnsToContents()
        self.vendas_table.horizontalHeader().setStretchLastSection(True)

    def update_estoque_table(self):
        self.estoque_table.setColumnCount(4)
        self.estoque_table.setHorizontalHeaderLabels(["Código", "Nome", "Preço", "Estoque"])
        
        self.estoque_table.setRowCount(len(self.produtos))
        for row, (codigo, produto) in enumerate(self.produtos.items()):
            self.estoque_table.setItem(row, 0, QTableWidgetItem(str(codigo)))
            self.estoque_table.setItem(row, 1, QTableWidgetItem(produto["nome"]))
            
            preco_item = QTableWidgetItem(f"R$ {produto['preco']:.2f}")
            preco_item.setForeground(QColor("#2196F3"))
            self.estoque_table.setItem(row, 2, preco_item)
            
            estoque_item = QTableWidgetItem(str(produto['estoque']))
            if produto['estoque'] < 5:
                estoque_item.setForeground(QColor("red"))
            self.estoque_table.setItem(row, 3, estoque_item)
            
        self.estoque_table.resizeColumnsToContents()
        self.estoque_table.horizontalHeader().setStretchLastSection(True)

    def show_fiado_context_menu(self, pos):
        menu = QMenu()
        pagar_action = menu.addAction("Marcar como Pago")
        pagar_parcial_action = menu.addAction("Pagamento Parcial")
        
        action = menu.exec_(self.fiado_table.mapToGlobal(pos))
        if action == pagar_action:
            self.pagar_divida()
        elif action == pagar_parcial_action:
            self.pagar_parcialmente_divida()

    def show_vendas_context_menu(self, pos):
        menu = QMenu()
        apagar_action = menu.addAction("Apagar Venda")
        
        action = menu.exec_(self.vendas_table.mapToGlobal(pos))
        if action == apagar_action:
            self.apagar_venda()

    def show_estoque_context_menu(self, pos):
        menu = QMenu()
        editar_action = menu.addAction("Editar Produto")
        apagar_action = menu.addAction("Apagar Produto")
        
        action = menu.exec_(self.estoque_table.mapToGlobal(pos))
        if action == editar_action:
            self.editar_produto()
        elif action == apagar_action:
            self.apagar_produto()

    def pagar_divida(self):
        selected_items = self.fiado_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Aviso", "Selecione uma dívida para pagar.")
            return
            
        row = selected_items[0].row()
        cliente = self.fiado_table.item(row, 0).text()
        
        if cliente in self.fiados:
            del self.fiados[cliente]
            QMessageBox.information(self, "Sucesso", f"Dívida de {cliente} foi marcada como paga.")
            self.salvar_dados()
            self.update_fiado_table()
            self.update_dashboard()

    def pagar_parcialmente_divida(self):
        selected_items = self.fiado_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Aviso", "Selecione uma dívida para pagar parcialmente.")
            return

        row = selected_items[0].row()
        cliente = self.fiado_table.item(row, 0).text()
        
        if cliente in self.fiados:
            total_divida = sum(d['total'] for d in self.fiados[cliente])
            valor_pago, ok = QInputDialog.getDouble(self, "Pagamento Parcial", f"Valor a ser pago da dívida de {cliente} (Total: R${total_divida:.2f}):",
                                                    min=0.01, max=total_divida, decimals=2)
            if ok:
                dividas_pendentes = []
                valor_restante = total_divida - valor_pago
                
                if valor_restante > 0.01:
                    # Distribui o valor restante em uma nova dívida ou atualiza
                    nova_divida = {
                        "produto": "Pagamento Parcial",
                        "quantidade": 1,
                        "preco_unitario": valor_restante,
                        "total": valor_restante,
                        "metodo_pagamento": "Fiado",
                        "complemento": "Saldo de dívida anterior",
                        "data_hora_str": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                        "data_hora_obj": datetime.datetime.now()
                    }
                    dividas_pendentes.append(nova_divida)
                    self.fiados[cliente] = dividas_pendentes
                    QMessageBox.information(self, "Sucesso", f"R$ {valor_pago:.2f} pago por {cliente}. Saldo restante: R${valor_restante:.2f}")
                else:
                    # Dívida paga completamente
                    del self.fiados[cliente]
                    QMessageBox.information(self, "Sucesso", f"Dívida de {cliente} foi completamente paga.")
                
                self.salvar_dados()
                self.update_fiado_table()
                self.update_dashboard()

    def apagar_venda(self):
        selected_items = self.vendas_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Aviso", "Selecione uma venda para apagar.")
            return
            
        row = selected_items[0].row()
        data_hora_str = self.vendas_table.item(row, 0).text()
        
        confirm = QMessageBox.question(self, "Confirmar Exclusão",
            "Tem certeza que deseja apagar esta venda? Esta ação é irreversível.",
            QMessageBox.Yes | QMessageBox.No)
            
        if confirm == QMessageBox.Yes:
            data_str = datetime.datetime.strptime(data_hora_str, "%d/%m/%Y %H:%M:%S").strftime("%Y-%m-%d")
            
            if data_str in self.vendas_gerais:
                for i, venda in enumerate(self.vendas_gerais[data_str]):
                    if venda.get("data_hora_str") == data_hora_str:
                        del self.vendas_gerais[data_str][i]
                        QMessageBox.information(self, "Sucesso", "Venda apagada com sucesso.")
                        self.salvar_dados()
                        self.update_vendas_table()
                        self.update_dashboard()
                        return

    def editar_produto(self):
        selected_items = self.estoque_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Aviso", "Selecione um produto para editar.")
            return
        
        row = selected_items[0].row()
        codigo = int(self.estoque_table.item(row, 0).text())
        
        if codigo not in self.produtos:
            QMessageBox.warning(self, "Erro", "Produto não encontrado.")
            return
            
        produto = self.produtos[codigo]
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Editar Produto: {produto['nome']}")
        form_layout = QFormLayout()
        
        nome_input = QLineEdit(produto['nome'])
        preco_input = QDoubleSpinBox()
        preco_input.setDecimals(2)
        preco_input.setMaximum(999.99)
        preco_input.setMinimum(0.01)
        preco_input.setValue(produto['preco'])
        estoque_input = QSpinBox()
        estoque_input.setMaximum(9999)
        estoque_input.setValue(produto['estoque'])
        
        form_layout.addRow("Nome:", nome_input)
        form_layout.addRow("Preço:", preco_input)
        form_layout.addRow("Estoque:", estoque_input)
        
        btn_salvar = ModernButton("Salvar Alterações", "#4CAF50")
        btn_salvar.clicked.connect(dialog.accept)
        
        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(btn_salvar)
        dialog.setLayout(layout)
        
        if dialog.exec_():
            produto['nome'] = nome_input.text().strip()
            produto['preco'] = preco_input.value()
            produto['estoque'] = estoque_input.value()
            produto['nome_norm'] = normalizar_texto(produto['nome'])
            
            self.salvar_dados()
            self.update_estoque_table()
            QMessageBox.information(self, "Sucesso", f"Produto '{produto['nome']}' atualizado com sucesso.")

    def apagar_produto(self):
        selected_items = self.estoque_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Aviso", "Selecione um produto para apagar.")
            return
            
        row = selected_items[0].row()
        codigo = int(self.estoque_table.item(row, 0).text())
        
        confirm = QMessageBox.question(self, "Confirmar Exclusão",
            "Tem certeza que deseja apagar este produto? Esta ação é irreversível.",
            QMessageBox.Yes | QMessageBox.No)
            
        if confirm == QMessageBox.Yes:
            if codigo in self.produtos:
                del self.produtos[codigo]
                QMessageBox.information(self, "Sucesso", "Produto apagado com sucesso.")
                self.salvar_dados()
                self.update_estoque_table()
                self.update_dashboard()

    def atualizar_estoque_rapido(self):
        texto = self.produto_update_input.text().strip()
        novo_estoque = self.estoque_update_input.value()
        
        if not texto:
            QMessageBox.warning(self, "Erro", "Digite o código ou nome do produto.")
            return
            
        produto_encontrado = None
        if texto.isdigit():
            codigo = int(texto)
            if codigo in self.produtos:
                produto_encontrado = self.produtos[codigo]
        else:
            termo_normalizado = normalizar_texto(texto)
            for prod in self.produtos.values():
                if termo_normalizado == prod.get("nome_norm", ""):
                    produto_encontrado = prod
                    break

        if produto_encontrado:
            produto_encontrado['estoque'] = novo_estoque
            QMessageBox.information(self, "Sucesso", f"Estoque de '{produto_encontrado['nome']}' atualizado para {novo_estoque}.")
            self.produto_update_input.clear()
            self.estoque_update_input.setValue(0)
            self.salvar_dados()
            self.update_estoque_table()
        else:
            QMessageBox.warning(self, "Erro", "Produto não encontrado.")
    
    def buscar_produto_update_input(self, texto):
        """Autocompletar o campo de atualização de estoque"""
        if not texto:
            self.produto_update_input.setCompleter(None)
            return
        
        termo_normalizado = normalizar_texto(texto)
        sugestoes = []
        for codigo, prod in self.produtos.items():
            if termo_normalizado in prod.get("nome_norm", "") or str(codigo) == texto:
                sugestoes.append(prod["nome"])
        
        if sugestoes:
            completer = QCompleter(sugestoes)
            completer.setCaseSensitivity(Qt.CaseInsensitive)
            completer.setFilterMode(Qt.MatchContains)
            self.produto_update_input.setCompleter(completer)
        else:
            self.produto_update_input.setCompleter(None)

    def definir_meta_diaria(self):
        meta, ok = QInputDialog.getDouble(self, "Definir Meta Diária", "Nova Meta Diária (R$):",
                                           min=0, decimals=2, value=self.metas['diaria'])
        if ok:
            self.metas['diaria'] = meta
            self.update_dashboard()
            self.salvar_dados()

    def definir_meta_semanal(self):
        meta, ok = QInputDialog.getDouble(self, "Definir Meta Semanal", "Nova Meta Semanal (R$):",
                                           min=0, decimals=2, value=self.metas['semanal'])
        if ok:
            self.metas['semanal'] = meta
            self.update_dashboard()
            self.salvar_dados()

    def update_dashboard(self):
        data_hoje_str = datetime.datetime.now().strftime("%Y-%m-%d")
        vendas_do_dia = self.vendas_gerais.get(data_hoje_str, [])
        total_vendas_dia = sum(venda["total"] for venda in vendas_do_dia if venda.get("metodo_pagamento") not in ["Suprimento", "Retirada"])
        
        total_fiados = sum(sum(d['total'] for d in dividas) for dividas in self.fiados.values())
        
        if self.vendas_dia_label:
            self.vendas_dia_label.setText(f"R$ {total_vendas_dia:.2f}")
            if total_vendas_dia >= self.metas["diaria"]:
                self.vendas_dia_label.setStyleSheet("color: #4CAF50; font-size: 24px; font-weight: bold;")
            else:
                self.vendas_dia_label.setStyleSheet("color: #333; font-size: 24px; font-weight: bold;")

        if self.meta_diaria_label:
            self.meta_diaria_label.setText(f"R$ {self.metas['diaria']:.2f}")

        if self.meta_semanal_label:
            self.meta_semanal_label.setText(f"R$ {self.metas['semanal']:.2f}")
            
        if self.total_fiados_label:
            self.total_fiados_label.setText(f"R$ {total_fiados:.2f}")

        self.update_dashboard_chart()
        self.update_top5_produtos()

    def update_top5_produtos(self):
        contagem_produtos = defaultdict(int)
        for vendas_dia in self.vendas_gerais.values():
            for venda in vendas_dia:
                contagem_produtos[venda["produto"]] += venda["quantidade"]
        
        top5 = sorted(contagem_produtos.items(), key=lambda x: x[1], reverse=True)[:5]
        
        self.top5_table.setRowCount(len(top5))
        for row, (produto, quantidade) in enumerate(top5):
            item_produto = QTableWidgetItem(produto)
            item_produto.setFlags(item_produto.flags() & ~Qt.ItemIsEditable)
            self.top5_table.setItem(row, 0, item_produto)
            
            item_quantidade = QTableWidgetItem(str(quantidade))
            item_quantidade.setFlags(item_quantidade.flags() & ~Qt.ItemIsEditable)
            self.top5_table.setItem(row, 1, item_quantidade)
            
        self.top5_table.resizeColumnsToContents()
        self.top5_table.horizontalHeader().setStretchLastSection(True)

    def toggle_status_caixa(self):
        if self.caixa["aberto"]:
            self.fechar_caixa()
        else:
            self.abrir_caixa()

    def abrir_caixa(self):
        if self.caixa["aberto"]:
            QMessageBox.information(self, "Aviso", "O caixa já está aberto.")
            return

        suprimento, ok = QInputDialog.getDouble(self, "Abrir Caixa", "Informe o suprimento inicial (R$):",
                                                 min=0, decimals=2)
        if ok:
            self.caixa["aberto"] = True
            self.caixa["suprimento_inicial"] = suprimento
            self.caixa["data_abertura"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.salvar_dados()
            
            # Adiciona o suprimento como uma venda para contagem de caixa
            suprimento_info = {
                "produto": "Suprimento Inicial",
                "quantidade": 1,
                "preco_unitario": suprimento,
                "total": suprimento,
                "metodo_pagamento": "Suprimento",
                "complemento": "Dinheiro inicial no caixa",
                "data_hora_str": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                "data_hora_obj": datetime.datetime.now()
            }
            data_hoje_str = datetime.datetime.now().strftime("%Y-%m-%d")
            if data_hoje_str not in self.vendas_gerais:
                self.vendas_gerais[data_hoje_str] = []
            self.vendas_gerais[data_hoje_str].append(suprimento_info)
            
            QMessageBox.information(self, "Sucesso", f"Caixa aberto com suprimento de R$ {suprimento:.2f}.")
            self.btn_status_caixa.setText("🔒 Fechar Caixa")
            self.btn_status_caixa.setStyleSheet("background-color: #F44336;")

    def fechar_caixa(self):
        if not self.caixa["aberto"]:
            QMessageBox.information(self, "Aviso", "O caixa já está fechado.")
            return
            
        data_hoje_str = datetime.datetime.now().strftime("%Y-%m-%d")
        vendas_do_dia = self.vendas_gerais.get(data_hoje_str, [])
        
        vendas_por_metodo = defaultdict(float)
        for venda in vendas_do_dia:
            if venda["metodo_pagamento"] != "Fiado":
                vendas_por_metodo[venda["metodo_pagamento"]] += venda["total"]

        total_dinheiro = vendas_por_metodo.get("Dinheiro", 0)
        total_pix = vendas_por_metodo.get("Pix", 0)
        total_cartao_debito = vendas_por_metodo.get("Débito", 0)
        total_cartao_credito = vendas_por_metodo.get("Crédito", 0)
        
        total_vendas_gerais = total_dinheiro + total_pix + total_cartao_debito + total_cartao_credito
        
        suprimento_inicial = self.caixa.get("suprimento_inicial", 0.0)
        total_a_recolher = total_dinheiro + suprimento_inicial
        
        relatorio = f"""
        RELATÓRIO DE FECHAMENTO DE CAIXA
        ------------------------------------
        Data: {data_hoje_str}
        
        Vendas por Método de Pagamento:
        - Dinheiro: R$ {total_dinheiro:.2f}
        - Pix: R$ {total_pix:.2f}
        - Cartão (Débito): R$ {total_cartao_debito:.2f}
        - Cartão (Crédito): R$ {total_cartao_credito:.2f}
        ------------------------------------
        - Total de Vendas: R$ {total_vendas_gerais:.2f}
        
        Fluxo de Caixa:
        - Suprimento Inicial: R$ {suprimento_inicial:.2f}
        - Total a Recolher: R$ {total_a_recolher:.2f}
        
        - Dívidas Fiado Pendentes: R$ {sum(sum(d['total'] for d in dividas) for dividas in self.fiados.values()):.2f}
        """
        
        QMessageBox.information(self, "Relatório de Caixa", relatorio)
        
        self.caixa["aberto"] = False
        self.caixa["suprimento_inicial"] = 0.0
        self.caixa["data_abertura"] = None
        self.salvar_dados()
        self.btn_status_caixa.setText("🔓 Abrir Caixa")
        self.btn_status_caixa.setStyleSheet("background-color: #4CAF50;")
        
    def fechar_caixa_resetar(self):
        confirm = QMessageBox.question(self, "Confirmar Fechamento e Reset",
            "Esta ação fechará o caixa e resetará o sistema. Você terá que cadastrar os produtos novamente. Continuar?",
            QMessageBox.Yes | QMessageBox.No)
            
        if confirm == QMessageBox.Yes:
            self.fechar_caixa()
            self.vendas_gerais.clear()
            self.fiados.clear()
            self.produtos.clear()
            self.salvar_dados()
            QMessageBox.information(self, "Sistema Resetado", "O sistema foi resetado com sucesso.")

    def carregar_dados(self):
        try:
            with open(ARQUIVO_DADOS, 'r', encoding='utf-8') as f:
                dados_brutos = json.load(f)
                
                # Carregar vendas
                self.vendas_gerais.clear()
                for data_str, vendas in dados_brutos.get("vendas_gerais", {}).items():
                    self.vendas_gerais[data_str] = [
                        {**v, "data_hora_obj": datetime.datetime.strptime(v["data_hora_str"], "%d/%m/%Y %H:%M:%S")}
                        for v in vendas
                    ]
                
                # Carregar fiados
                self.fiados.clear()
                for cliente, dividas in dados_brutos.get("fiados", {}).items():
                    self.fiados[cliente] = [
                        {**d, "data_hora_obj": datetime.datetime.strptime(d["data_hora_str"], "%d/%m/%Y %H:%M:%S")}
                        for d in dividas
                    ]
                
                # Carregar outros dados
                produtos_temp = dados_brutos.get("produtos", {})
                self.produtos = {int(k): v for k, v in produtos_temp.items()}
                self.metas = dados_brutos.get("metas", self.metas)
                self.caixa = dados_brutos.get("caixa", self.caixa)
                
                # Normalizar nomes para busca
                for codigo, prod in self.produtos.items():
                    prod["nome_norm"] = normalizar_texto(prod["nome"])
                
                print("Dados carregados com sucesso.")
        except FileNotFoundError:
            print("Arquivo de dados não encontrado. Criando um novo.")
        except json.JSONDecodeError:
            print("Erro ao decodificar o arquivo de dados. O arquivo pode estar corrompido.")

    def salvar_dados(self):
        dados_salvar = {
            "vendas_gerais": {
                data: [
                    {k: v for k, v in venda.items() if k != "data_hora_obj"}
                    for venda in vendas
                ]
                for data, vendas in self.vendas_gerais.items()
            },
            "fiados": {
                cliente: [
                    {k: v for k, v in divida.items() if k != "data_hora_obj"}
                    for divida in dividas
                ]
                for cliente, dividas in self.fiados.items()
            },
            "produtos": {str(k): v for k, v in self.produtos.items()},
            "metas": self.metas,
            "caixa": self.caixa
        }
        
        try:
            with open(ARQUIVO_DADOS, 'w', encoding='utf-8') as f:
                json.dump(dados_salvar, f, indent=4, ensure_ascii=False)
            print("Dados salvos com sucesso.")
        except IOError as e:
            print(f"Erro ao salvar dados: {e}")

def main():
    if not QApplication.instance():
        app = QApplication(sys.argv)
    else:
        app = QApplication.instance()
    
    # Estilo da aplicação
    app.setStyleSheet("""
        QToolTip {
            border: 1px solid #1976D2;
            background-color: #E3F2FD;
            color: black;
            padding: 5px;
            border-radius: 5px;
            opacity: 200;
        }
    """)
    
    window = NexusApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()