from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date
from datetime import datetime

class ClubSession(models.Model):
    _name = 'club.session'
    _description = 'Club Game Session'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(
        string='Session Name',
        required=True,
        tracking=True
    )
    date = fields.Date(
        string='Session Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True
    )
    club_id = fields.Many2one(
        'res.partner',
        string='Club/Organizer',
        domain=[('is_club', '=', True)],
        required=True,
        tracking=True
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('processed', 'Processed'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True)
    
    match_line_ids = fields.One2many(
        'club.match.line',
        'session_id',
        string='Matches',
        copy=True
    )
    
    total_matches = fields.Integer(
        string='Total Matches',
        compute='_compute_session_stats',
        store=True
    )
    total_players = fields.Integer(
        string='Unique Players',
        compute='_compute_session_stats',
        store=True
    )
    
    notes = fields.Text(string='Notes')
    active = fields.Boolean(string='Active', default=True)

    @api.depends('match_line_ids')
    def _compute_session_stats(self):
        for session in self:
            session.total_matches = len(session.match_line_ids)
            players = set()
            for match in session.match_line_ids:
                if match.player_1_id:
                    players.add(match.player_1_id.id)
                if match.player_2_id:
                    players.add(match.player_2_id.id)
                if match.player_3_id:
                    players.add(match.player_3_id.id)
                if match.player_4_id:
                    players.add(match.player_4_id.id)
            session.total_players = len(players)

    @api.model
    def create(self, vals):
        if not vals.get('club_id'):
            club = self.env['res.partner'].browse(vals.get('club_id'))
            date_val = vals.get('date', fields.Date.today())
            # Convertir a objeto date si es string
            if isinstance(date_val, str):
                date_obj = fields.Date.to_date(date_val)
            else:
                date_obj = date_val
            # Formatear como dd-mm-yyyy
            date_str = date_obj.strftime('%d/%m/%Y')
            vals['name'] = f"Session {date_str} - {club.name}"
        return super().create(vals)

    def action_confirm(self):
        for session in self:
            if not session.match_line_ids:
                raise ValidationError('Cannot confirm a session with no matches.')
            for match in session.match_line_ids:
                if not match.player_1_id or not match.player_2_id or not match.player_3_id or not match.player_4_id:
                    raise ValidationError(f'Match on line {match.id} is incomplete. All four players are required.')
                if not match.winner_team:
                    raise ValidationError(f'Match on line {match.id} has no winner.')
                if match.score_team_1 < 0 or match.score_team_2 < 0:
                    raise ValidationError(f'Match on line {match.id} has invalid scores.')
            session.match_line_ids.with_context(skip_validation=True)._compute_winner()
            session.write({'state': 'confirmed'})
            # Recoger jugadores únicos de la sesión
            players = set()
            for match in session.match_line_ids:
                players.add(match.player_1_id)
                players.add(match.player_2_id)
                players.add(match.player_3_id)
                players.add(match.player_4_id)
            # Recalcular estadísticas
            if players:
                self.env['res.partner'].browse([p.id for p in players])._compute_game_statistics()
        return True
        

    def action_process(self):
        self.write({'state': 'processed'})
        return True

    def action_cancel(self):
        for session in self:
            club_id = session.club_id.id
            if session.state == 'draft' and not session.match_line_ids:
                session.unlink()
            else:
                session.write({'state': 'cancelled'})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sessions',
            'res_model': 'club.session',
            'view_mode': 'list,form,calendar,pivot,graph',
            'domain': [('club_id', '=', club_id)],
            'context': {'default_club_id': club_id},
            'target': 'current',
        }

    def action_draft(self):
        self.write({'state': 'draft'})
        return True

    def action_edit(self):
        """Change session state to draft to allow editing."""
        self.ensure_one()
        self.write({'state': 'draft'})
        # Recargar la vista para actualizar los botones
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    @api.onchange('club_id', 'date')
    def _onchange_club_date(self):
        if self.club_id and self.date and not self.name:
            date_str = self.date.strftime('%d/%m/%Y')
            self.name = f"Session {date_str} - {self.club_id.name}"

    @api.model
    def _cleanup_empty_draft_sessions(self):
        empty_sessions = self.search([('state', '=', 'draft'), ('match_line_ids', '=', False)])
        empty_sessions.unlink()
        incomplete_sessions = self.search([('state', '=', 'draft'), ('match_line_ids', '!=', False)])
        for session in incomplete_sessions:
            if any(not match.winner_team for match in session.match_line_ids):
                session.unlink()
        return True

    def action_back_to_club_sessions(self):
        """Regresa a la lista de sesiones del club actual, eliminando la sesión si está vacía."""
        self.ensure_one()
        club_id = self.club_id.id
        # Si la sesión está en borrador y sin partidas, la eliminamos
        if self.state == 'draft' and not self.match_line_ids:
            self.unlink()
        # Abrir las sesiones del club
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sessions',
            'res_model': 'club.session',
            'view_mode': 'list,form,calendar,pivot,graph',
            'domain': [('club_id', '=', club_id)],
            'context': {'default_club_id': club_id},
            'target': 'current',
        }