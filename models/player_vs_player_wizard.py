from odoo import models, fields, api

class PlayerVsPlayerLine(models.TransientModel):
    _name = 'player.vs.player.line'
    _description = 'Línea de estadísticas jugador vs jugador'

    wizard_id = fields.Many2one('player.vs.player.wizard')
    opponent_id = fields.Many2one('res.partner', string='Oponente', domain=[('is_player', '=', True)])
    matches_played = fields.Integer(string='Partidas jugadas')
    wins = fields.Integer(string='Victorias')
    losses = fields.Integer(string='Derrotas')
    win_rate = fields.Float(string='Porcentaje de victorias', compute='_compute_win_rate')

    @api.depends('matches_played', 'wins')
    def _compute_win_rate(self):
        for line in self:
            line.win_rate = (line.wins / line.matches_played * 100) if line.matches_played else 0.0


class PlayerVsPlayerWizard(models.TransientModel):
    _name = 'player.vs.player.wizard'
    _description = 'Estadísticas de un jugador contra otros jugadores'

    player_id = fields.Many2one('res.partner', string='Jugador', required=True, domain=[('is_player', '=', True)])
    line_ids = fields.One2many('player.vs.player.line', 'wizard_id', string='Estadísticas')

    def action_compute(self):
        self.ensure_one()
        lines = []
        other_players = self.env['res.partner'].search([('is_player', '=', True), ('id', '!=', self.player_id.id)])
        
        for opponent in other_players:
            # Buscar partidas donde ambos jugadores participaron
            all_matches = self.env['club.match.line'].search([
                '|', '|', '|',
                ('player_1_id', 'in', [self.player_id.id, opponent.id]),
                ('player_2_id', 'in', [self.player_id.id, opponent.id]),
                ('player_3_id', 'in', [self.player_id.id, opponent.id]),
                ('player_4_id', 'in', [self.player_id.id, opponent.id])
            ])
            # Filtrar aquellas donde están en equipos distintos
            matches = self.env['club.match.line']
            for match in all_matches:
                # Determinar equipo del jugador
                player_team = None
                if match.player_1_id.id == self.player_id.id or match.player_2_id.id == self.player_id.id:
                    player_team = 1
                elif match.player_3_id.id == self.player_id.id or match.player_4_id.id == self.player_id.id:
                    player_team = 2
                # Determinar equipo del oponente
                opponent_team = None
                if match.player_1_id.id == opponent.id or match.player_2_id.id == opponent.id:
                    opponent_team = 1
                elif match.player_3_id.id == opponent.id or match.player_4_id.id == opponent.id:
                    opponent_team = 2
                # Si están en equipos distintos (y ambos están en algún equipo)
                if player_team and opponent_team and player_team != opponent_team:
                    matches |= match
            
            # Contar victorias del jugador
            wins = 0
            for match in matches:
                if (match.player_1_id.id == self.player_id.id or match.player_2_id.id == self.player_id.id) and match.winner_team == '1':
                    wins += 1
                elif (match.player_3_id.id == self.player_id.id or match.player_4_id.id == self.player_id.id) and match.winner_team == '2':
                    wins += 1
            
            if matches:
                lines.append((0, 0, {
                    'opponent_id': opponent.id,
                    'matches_played': len(matches),
                    'wins': wins,
                    'losses': len(matches) - wins,
                }))
        
        self.line_ids = lines
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'player.vs.player.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }