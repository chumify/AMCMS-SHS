<script lang="ts">
	interface Props {
		type: 'terms' | 'privacy';
	}

	let { type }: Props = $props();
</script>

{#if type === 'terms'}
	<div class="space-y-6 text-sm leading-7 text-body">
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Purpose and authorized access</h2>
			<p>
				The Attendance Monitoring and Case Management System (AMCMS) supports authorized school attendance, student-support,
				appointment, and administrative workflows for Central Luzon College of Science and Technology (CELTECH). Access is for
				the school-related purpose assigned to your role. Use only your own account, and access only information you are authorized
				to handle.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Account security and responsible handling</h2>
			<p>
				Keep your account ID, password, and verification links private. Change any shared or temporary password promptly, use a
				unique password, and sign out on shared devices. Handle student information only as authorized for school duties and
				approved procedures. Promptly report suspected account compromise or accidental disclosure to CELTECH through its official
				communication channels.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Prohibited use</h2>
			<p>
				Do not impersonate another user; access, alter, or disclose records without authorization; misuse information for a
				personal purpose; circumvent authentication or role restrictions; introduce malicious code; or disrupt or interfere with
				the system. Such conduct may result in access suspension and referral through applicable school procedures or to competent
				authorities.
			</p>
			<p>
				Use of computer systems is subject to applicable Philippine law, including
				<a class="font-semibold text-primary underline" href="https://lawphil.net/statutes/repacts/ra2012/ra_10175_2012.html" target="_blank" rel="noreferrer">Republic Act No. 10175 (Cybercrime Prevention Act of 2012)</a>,
				as applicable.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Records and system availability</h2>
			<p>
				Enter information accurately and follow CELTECH’s record-correction and approval procedures. AMCMS records do not replace
				official school records unless CELTECH has formally designated them for that purpose. The system may be changed or
				interrupted; do not treat it as the sole repository for official records.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Privacy and applicable policies</h2>
			<p>
				Personal information must be handled under the
				<a class="font-semibold text-primary underline" href="https://lawphil.net/statutes/repacts/ra2012/ra_10173_2012.html" target="_blank" rel="noreferrer">Data Privacy Act of 2012 (Republic Act No. 10173)</a>,
				its Implementing Rules and Regulations, and CELTECH’s privacy policies.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Changes and support</h2>
			<p>
				CELTECH may update these terms as system features and school requirements change. For questions about an account or
				authorized access, contact CELTECH through its official communication channels.
			</p>
		</section>
	</div>
{:else}
	<div class="space-y-6 text-sm leading-7 text-body">
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Who is responsible</h2>
			<p>
				Central Luzon College of Science and Technology (CELTECH) is the Personal Information Controller for personal information
				processed through AMCMS for its school purposes. Privacy questions or requests may be directed to CELTECH through its
				official communication channels.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Information the system may handle</h2>
			<p>
				Depending on enabled features, AMCMS may process account IDs, names, profile email addresses, role assignments,
				authentication and security events, attendance and class records, appointments, notifications, and student-support or
				case-management information submitted by authorized users. Records may contain sensitive personal information protected by
				law. CELTECH limits collection to information relevant to school purposes.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Purposes and lawful basis</h2>
			<p>
				Information is used to authenticate users, support role-based school workflows, maintain attendance and related records,
				manage student-support activities, send account verification or password-recovery messages, and protect system security.
				Processing follows the transparency, legitimate-purpose, and proportionality principles of the Data Privacy Act of 2012
				(Republic Act No. 10173). CELTECH processes personal information under an applicable basis in Section 12 and sensitive
				personal information under an applicable condition in Section 13 of that Act.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Access, sharing, and storage</h2>
			<p>
				Access is limited to personnel with an authorized school role and a need to know. Hosting, email, and technical service
				providers may process information on CELTECH’s behalf under appropriate safeguards. Information is retained according to
				CELTECH’s applicable school-records retention requirements and securely disposed of or anonymized when no longer needed,
				subject to applicable law.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Security and incident handling</h2>
			<p>
				AMCMS uses safeguards such as password hashing, access controls, and expiring one-time email links. CELTECH maintains
				organizational, physical, and technical safeguards under Section 20 of RA 10173, reviews access, protects backups, and
				follows applicable breach-response and notification requirements. No online system can guarantee absolute security.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Your rights and requests</h2>
			<p>
				Subject to the conditions and exceptions in law, data subjects may exercise rights under Section 16 of RA 10173, including
				the rights to be informed, access, object, erasure or blocking, damages, file a complaint, and data portability where
				applicable. Submit a privacy request to CELTECH through its official communication channels. CELTECH may ask for
				information needed to verify the requester’s identity and handle the request lawfully.
			</p>
		</section>
		<section>
			<h2 class="font-heading text-lg font-bold text-deep-forest">Legal framework and updates</h2>
			<p>
				This notice is governed by
				<a class="font-semibold text-primary underline" href="https://lawphil.net/statutes/repacts/ra2012/ra_10173_2012.html" target="_blank" rel="noreferrer">Republic Act No. 10173</a>
				and its Implementing Rules and Regulations. CELTECH may update this notice when its data practices or applicable
				requirements change. Additional information is available from the
				<a class="font-semibold text-primary underline" href="https://privacy.gov.ph/" target="_blank" rel="noreferrer">National Privacy Commission</a>.
			</p>
		</section>
	</div>
{/if}
