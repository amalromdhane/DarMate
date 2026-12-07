
import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../../../core/auth.service';
import { ToastService } from '../../../../core/toast.service';
import { RentalRequest } from '../../../../models';
import { StatusLabelPipe } from '../../../../shared/pipes/status-label.pipe';
import { RentalService } from '../../services/rental.service';
import { IconComponent } from '../../../../shared/components/icon/icon.component';

// Keep these imports only if they exist in your project.
// Adjust their paths if necessary.
import { Img, mediaUrls } from '../../../../shared/utils/media';

@Component({
  selector: 'app-rental-list',
  standalone: true,
  imports: [
    RouterLink,
    IconComponent,
    StatusLabelPipe,
    DecimalPipe
  ],
  templateUrl: './rental-list.component.html',
  styleUrl: './rental-list.component.css'
})
export class RentalListComponent implements OnInit {

  private svc = inject(RentalService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private toast = inject(ToastService);

  auth = inject(AuthService);

  // --------------------------------------------------
  // Permissions according to the user's role
  // --------------------------------------------------

  canSent = computed(() => this.auth.isSeeker());
  canReceived = computed(() => this.auth.isOwner());

  both = computed(() => this.canSent() && this.canReceived());

  heading = computed(() =>
    this.both()
      ? 'Demandes de location'
      : this.canReceived()
        ? 'Demandes reçues'
        : 'Mes demandes'
  );

  box = signal<'sent' | 'received'>(
    this.auth.isSeeker() ? 'sent' : 'received'
  );

  // --------------------------------------------------
  // Data and UI states
  // --------------------------------------------------

  items = signal<RentalRequest[]>([]);

  loading = signal(true);
  paying = signal<number | null>(null);

  busy = signal<number[]>([]);
  filter = signal('');
  reviewing = signal<number | null>(null);

  skeletons = [1, 2, 3];

  // --------------------------------------------------
  // Statistics
  // --------------------------------------------------

  counts = computed(() => {
    const m = new Map<string, number>();

    for (const r of this.items()) {
      m.set(r.status, (m.get(r.status) ?? 0) + 1);
    }

    return [...m];
  });

  visible = computed(() =>
    this.items().filter(
      r => !this.filter() || r.status === this.filter()
    )
  );

  pending = computed(() =>
    this.items().filter(r => r.status === 'PENDING').length
  );

  accepted = computed(() =>
    this.items().filter(
      r => r.status === 'ACCEPTED' || r.status === 'CONFIRMED'
    ).length
  );

  // --------------------------------------------------
  // Initialization and Stripe return handling
  // --------------------------------------------------

  ngOnInit(): void {
    this.load();

    const { payment, request_id } = this.route.snapshot.queryParams;

    if (payment === 'success' && request_id) {
      this.svc.syncPayment(+request_id).subscribe({
        next: r => {
          this.toast.show(
            r.status === 'CONFIRMED'
              ? 'Paiement reçu : location confirmée !'
              : 'Paiement en cours de validation, la location sera confirmée dans un instant.'
          );

          this.load();
        },
        error: () => {
          this.toast.show(
            'Impossible de vérifier le paiement pour le moment.',
            true
          );
        }
      });
    } else if (payment === 'cancelled') {
      this.toast.show(
        "Paiement annulé : aucun montant n'a été débité.",
        true
      );
    }

    // Remove Stripe query parameters from the URL
    if (payment) {
      this.router.navigate([], {
        queryParams: {},
        replaceUrl: true
      });
    }
  }

  // --------------------------------------------------
  // Switch between sent and received requests
  // --------------------------------------------------

  setBox(b: 'sent' | 'received'): void {
    if (b === this.box()) return;

    if (
      (b === 'sent' && !this.canSent()) ||
      (b === 'received' && !this.canReceived())
    ) {
      return;
    }

    this.box.set(b);
    this.filter.set('');
    this.reviewing.set(null);

    this.load();
  }

  // --------------------------------------------------
  // Load rental requests
  // --------------------------------------------------

  load(): void {
    this.loading.set(true);

    this.svc.list(this.box()).subscribe({
      next: i => {
        this.items.set(i);
        this.loading.set(false);
      },
      error: () => {
        this.loading.set(false);
        this.toast.show('Impossible de charger les demandes.', true);
      }
    });
  }

  // --------------------------------------------------
  // Get property cover image
  // --------------------------------------------------

  cover(r: RentalRequest): string | null {
    const p = r.property as unknown as Record<string, unknown> | undefined;

    if (!p) return null;

    const first = mediaUrls(p['images'] as Img[] | undefined)[0];

    if (first) return first;

    const c = (
      p['cover_url'] ??
      p['image_url'] ??
      p['cover'] ??
      p['main_image'] ??
      p['thumbnail']
    ) as string | undefined;

    return c
      ? mediaUrls([{ id: 0, url: c }])[0] ?? null
      : null;
  }

  // --------------------------------------------------
  // Common action handler
  // --------------------------------------------------

  private run(
    r: RentalRequest,
    call: Observable<unknown>,
    ok: string
  ): void {
    this.busy.update(l => [...l, r.id]);

    call.subscribe({
      next: () => {
        this.busy.update(l => l.filter(id => id !== r.id));
        this.toast.show(ok);
        this.load();
      },
      error: () => {
        this.busy.update(l => l.filter(id => id !== r.id));
        this.toast.show('Une erreur est survenue.', true);
      }
    });
  }

  // --------------------------------------------------
  // Accept or reject a request
  // --------------------------------------------------

  setStatus(r: RentalRequest, s: string, ok: string): void {
    this.run(r, this.svc.setStatus(r.id, s), ok);
  }

  // --------------------------------------------------
  // Confirm a rental (if this action is used separately)
  // --------------------------------------------------

  confirm(r: RentalRequest): void {
    this.run(
      r,
      this.svc.confirm(r.id),
      'Location confirmée.'
    );
  }

  // --------------------------------------------------
  // Stripe checkout
  // --------------------------------------------------

  pay(r: RentalRequest): void {
    this.paying.set(r.id);

    this.svc.checkout(r.id).subscribe({
      next: c => {
        window.location.href = c.checkout_url;
      },
      error: () => {
        this.paying.set(null);
        this.toast.show(
          'Impossible de démarrer le paiement.',
          true
        );
      }
    });
  }
}
