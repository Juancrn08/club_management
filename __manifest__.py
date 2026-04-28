{
    'name': 'Club Management System',
    'version': '18.0.1.0.0',
    'category': 'Sports',
    'summary': 'Manage club games, sessions, and player statistics',
    'description': """
        Module for managing club games and tournaments
        - Register game sessions (daily or multi-day)
        - Bulk game registration
        - Individual and team games
        - Player statistics tracking
        - Club management
        - Future ELO rating system support
    """,
    'author': 'Smartdomino',
    'website': 'https://www.smartdomino.com',
    'depends': [
        'base',
        'mail',
        'contacts',
    ],
    'data': [
        'security/club_security.xml',
        'security/ir.model.access.csv',
        'data/club_data.xml',
        'report/club_reports.xml',
        'views/club_team_views.xml',
        'views/club_action.xml',
        'views/res_partner_views.xml',
        'views/club_kanban_views.xml',
        'views/club_session_views.xml',
        'views/player_stats_wizard.xml',
        'views/menus.xml',
        
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}