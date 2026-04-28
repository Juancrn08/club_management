from odoo import models, fields, api

class PairVsPlayerLine(models.TransientModel):
    _name = 'pair.vs.player.line'
    _description = 'Línea de estadísticas pareja vs jugador'

    wizard_id = fields.Many2one('pair.vs.player.wizard')
    opponent_id = fields.Many2one('res.partner', string='Jugador oponente', domain=[('is_player', '=', True)])
    matches_played = fields.Integer(string='Partidas jugadas')
    wins = fields.Integer(string='Victorias de la pareja')
    losses = fields.Integer(string='Derrotas de la pareja')
    win_rate = fields.Float(string='Porcentaje de victorias', compute='_compute_win_rate')

    @api.depends('matches_played', 'wins')
    def _compute_win_rate(self):
        for line in self:
            line.win_rate = (line.wins / line.matches_played * 100) if line.matches_played else 0.0


class PairVsPlayerWizard(models.TransientModel):
    _name = 'pair.vs.player.wizard'
    _description = 'Estadísticas de una pareja contra jugadores individuales'

    pair_id = fields.Many2one('club.team', string='Pareja', required=True)
    player1_id = fields.Many2one('res.partner', string='Jugador 1', related='pair_id.player1_id', readonly=True)
    player2_id = fields.Many2one('res.partner', string='Jugador 2', related='pair_id.player2_id', readonly=True)
    line_ids = fields.One2many('pair.vs.player.line', 'wizard_id', string='Estadísticas')

    def action_compute(self):
        self.ensure_one()
        lines = []
        # Obtener todos los jugadores que no sean los dos de la pareja
        all_players = self.env['res.partner'].search([
            ('is_player', '=', True),
            ('id', 'not in', [self.player1_id.id, self.player2_id.id])
        ])
        for opponent in all_players:
            # Buscar partidas donde la pareja (player1 y player2) jugaron juntos en el mismo equipo
            # y el oponente jugó en el equipo contrario (con cualquier compañero)
            matches = self.env['club.match.line'].search([
                '&',
                '|',
                '&', ('player_1_id', '=', self.player1_id.id), ('player_2_id', '=', self.player2_id.id),
                '&', ('player_3_id', '=', self.player1_id.id), ('player_4_id', '=', self.player2_id.id),
                '|',
                ('player_1_id', '=', opponent.id), ('player_2_id', '=', opponent.id),
                ('player_3_id', '=', opponent.id), ('player_4_id', '=', opponent.id)
            ])
            # Filtrar solo aquellas donde el oponente está en el equipo contrario a la pareja
            valid_matches = self.env['club.match.line']
            for match in matches:
                # Verificar si la pareja está en Team 1 y el oponente en Team 2, o viceversa
                pair_in_team1 = (match.player_1_id.id == self.player1_id.id and match.player_2_id.id == self.player2_id.id) or \
                                (match.player_1_id.id == self.player2_id.id and match.player_2_id.id == self.player1_id.id)
                pair_in_team2 = (match.player_3_id.id == self.player1_id.id and match.player_4_id.id == self.player2_id.id) or \
                                (match.player_3_id.id == self.player2_id.id and match.player_4_id.id == self.player1_id.id)
                opponent_in_team1 = (match.player_1_id.id == opponent.id or match.player_2_id.id == opponent.id)
                opponent_in_team2 = (match.player_3_id.id == opponent.id or match.player_4_id.id == opponent.id)
                if (pair_in_team1 and opponent_in_team2) or (pair_in_team2 and opponent_in_team1):
                    valid_matches |= match
            # Contar victorias de la pareja
            wins = 0
            for match in valid_matches:
                if (match.player_1_id.id == self.player1_id.id and match.player_2_id.id == self.player2_id.id) or \
                   (match.player_1_id.id == self.player2_id.id and match.player_2_id.id == self.player1_id.id):
                    # Pareja en Team 1
                    if match.winner_team == '1':
                        wins += 1
                else:
                    # Pareja en Team 2
                    if match.winner_team == '2':
                        wins += 1
            if valid_matches:
                lines.append((0, 0, {
                    'opponent_id': opponent.id,
                    'matches_played': len(valid_matches),
                    'wins': wins,
                    'losses': len(valid_matches) - wins,
                }))
        self.line_ids = lines
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'pair.vs.player.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }