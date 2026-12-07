import { DecimalPipe } from '@angular/common';
import { Component, inject, OnInit, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ToastService } from '../../../../core/toast.service';
import { RentalRequest } from '../../../../models';
import { StatusLabelPipe } from '../../../../shared/pipes/status-label.pipe';
import { RentalService } from '../../services/rental.service';
@Component({ selector: 'app-rental-list', standalone: true, imports: [RouterLink, DecimalPipe, StatusLabelPipe], templateUrl: './rental-list.component.html', styleUrl: './rental-list.component.css' })
export class RentalListComponent implements OnInit {
  private svc = inject(RentalService); private route = inject(ActivatedRoute); private router = inject(Router); private toast = inject(ToastService);
  box = signal<'sent' | 'received'>('sent'); items = signal<RentalRequest[]>([]); paying = signal<number | null>(null);
  ngOnInit(): void {
    this.load();
    // retour de la page de paiement Stripe
    const { payment, request_id } = this.route.snapshot.queryParams;
    if (payment === 'success' && request_id) {
      this.svc.syncPayment(+request_id).subscribe({
        next: r => { this.toast.show(r.status === 'CONFIRMED' ? 'Paiement reçu : location confirmée !' : 'Paiement en cours de validation, la location sera confirmée dans un instant.'); this.load(); },
        error: () => this.toast.show('Impossible de vérifier le paiement pour le moment.', true),
      });
    } else if (payment === 'cancelled') { this.toast.show('Paiement annulé : aucun montant n\'a été débité.', true); }
    if (payment) { this.router.navigate([], { queryParams: {}, replaceUrl: true }); }
  }
  setBox(b: 'sent' | 'received'): void { this.box.set(b); this.load(); }
  load(): void { this.svc.list(this.box()).subscribe(i => this.items.set(i)); }
  setStatus(r: RentalRequest, s: string): void { this.svc.setStatus(r.id, s).subscribe(() => this.load()); }
  /** « Confirmer et payer » : le serveur calcule loyer + 5 % puis on redirige vers Stripe. */
  pay(r: RentalRequest): void {
    this.paying.set(r.id);
    this.svc.checkout(r.id).subscribe({ next: c => { window.location.href = c.checkout_url; }, error: () => this.paying.set(null) });
  }
}
