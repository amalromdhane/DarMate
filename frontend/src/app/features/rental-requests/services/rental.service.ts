import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { toParams } from '../../../core/http-params';
import { Checkout, RentalRequest } from '../../../models';
@Injectable({ providedIn: 'root' })
export class RentalService {
  private http = inject(HttpClient); private u = `${environment.apiUrl}/rental-requests`;
  list(box: 'sent' | 'received', status?: string): Observable<RentalRequest[]> { return this.http.get<RentalRequest[]>(this.u, { params: toParams({ box, status }) }); }
  create(b: { property_id: number; message: string; desired_move_in: string | null; group_id: number | null }): Observable<RentalRequest> { return this.http.post<RentalRequest>(this.u, b); }
  setStatus(id: number, status: string): Observable<RentalRequest> { return this.http.patch<RentalRequest>(`${this.u}/${id}/status`, { status }); }
  /** Le client confirme : le serveur ajoute 5 % puis renvoie l'URL de paiement Stripe. */
  checkout(id: number): Observable<Checkout> { return this.http.post<Checkout>(`${this.u}/${id}/checkout`, {}); }
  /** Au retour de Stripe : le serveur vérifie le paiement auprès de Stripe et confirme la location. */
  syncPayment(id: number): Observable<RentalRequest> { return this.http.post<RentalRequest>(`${this.u}/${id}/payment/sync`, {}); }
}
