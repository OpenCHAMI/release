Name:           openchami
Version:        %{version}
Release:        %{rel}
Summary:        OpenCHAMI RPM package

License:        MIT
URL:            https://openchami.org
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

Requires:       podman
Requires:       jq
Requires:       curl
Requires:       python3
Requires(post): coreutils
Requires(post): openssl
Requires(post): hostname
Requires(post): sed

%description
The quadlets, systemd units, and config files for the Open Composable, Heterogeneous, Adaptable Management Infrastructure

%prep
%setup -q

%build
# nothing to build

%install
# 1) Install config, unit, and script files
mkdir -p %{buildroot}/etc/openchami/configs \
         %{buildroot}/etc/openchami/pg-init \
         %{buildroot}/usr/share/containers/systemd \
         %{buildroot}/usr/lib/systemd/system \
         %{buildroot}/usr/bin \
         %{buildroot}/usr/sbin \
         %{buildroot}/etc/profile.d \
         %{buildroot}/usr/libexec/openchami

mkdir -p %{buildroot}/usr/share/openchami/validation/policies

cp -r systemd/configs/*                     %{buildroot}/etc/openchami/configs/
cp -r systemd/containers/*                  %{buildroot}/usr/share/containers/systemd/
cp -r systemd/volumes/*                     %{buildroot}/usr/share/containers/systemd/
cp -r systemd/networks/*                    %{buildroot}/usr/share/containers/systemd/
cp -r systemd/targets/*                     %{buildroot}/usr/lib/systemd/system/
cp -r systemd/system/*                      %{buildroot}/usr/lib/systemd/system/
cp scripts/bootstrap_openchami.sh           %{buildroot}/usr/libexec/openchami/
cp scripts/openchami-certificate-update     %{buildroot}/usr/bin/
cp scripts/openchami_profile.sh             %{buildroot}/etc/profile.d/openchami.sh
cp scripts/multi-psql-db.sh                 %{buildroot}/etc/openchami/pg-init/multi-psql-db.sh
cp scripts/ohpc-nodes.sh                    %{buildroot}/usr/libexec/openchami/
cp scripts/tokensmith_bootstrap_token       %{buildroot}/usr/sbin/
install -m 0755 scripts/openchami-validate-endpoints %{buildroot}/usr/bin/
install -m 0644 validation/policies/* %{buildroot}/usr/share/openchami/validation/policies/

chmod +x %{buildroot}/usr/libexec/openchami/bootstrap_openchami.sh
chmod +x %{buildroot}/usr/libexec/openchami/ohpc-nodes.sh
chmod +x %{buildroot}/usr/libexec/openchami/bootstrap_openchami.sh
chmod +x %{buildroot}/usr/bin/openchami-certificate-update
chmod +x %{buildroot}/usr/libexec/openchami/ohpc-nodes.sh
chmod 0700 %{buildroot}/usr/sbin/tokensmith_bootstrap_token

chmod 644 %{buildroot}/etc/openchami/configs/*
chmod 600 %{buildroot}/etc/openchami/configs/openchami.env
chmod 755 %{buildroot}/etc/openchami/configs/haproxy.d
chmod 644 %{buildroot}/etc/openchami/configs/haproxy.d/*

%files
%license LICENSE LICENSES/MIT.txt
%doc docs/endpoint-validation.md
%config(noreplace) /etc/openchami/configs/*
/usr/share/containers/systemd/*
/usr/lib/systemd/system/openchami.target
/usr/lib/systemd/system/openchami-cert-renewal.service
/usr/lib/systemd/system/openchami-cert-renewal.timer
/usr/lib/systemd/system/openchami-cert-trust.service
/usr/libexec/openchami/bootstrap_openchami.sh
/usr/libexec/openchami/ohpc-nodes.sh
/etc/profile.d/openchami.sh
/etc/openchami/pg-init/multi-psql-db.sh
/usr/bin/openchami-certificate-update
/usr/sbin/tokensmith_bootstrap_token
/usr/bin/openchami-validate-endpoints
/usr/share/openchami/validation/policies/*

%pre
# Any pre-existing OpenCHAMI quadlets in /etc/containers/systemd could
# unintentionally override the installed quadlets. Exit if any remaining are
# found, name them, and link to migration guide.
found=''
for unit in \
    acme-deploy.container \
    acme-register.container \
    boot-service.container \
    bss-init.container \
    bss.container \
    cloud-init-server.container \
    coresmd.container \
    coresmd-coredhcp.container \
    coresmd-coredns.container \
    haproxy.container \
    metadata-service.container \
    hydra-gen-jwks.container \
    hydra-migrate.container \
    hydra.container \
    opaal-idp.container \
    opaal.container \
    postgres.container \
    smd-init.container \
    smd.container \
    step-ca.container \
    tokensmith.container \
    openchami-cert-internal.network \
    openchami-external.network \
    openchami-internal.network \
    openchami-jwt-internal.network \
    acme-certs.volume \
    boot-service-data.volume \
    cloud-init-data.volume \
    haproxy-certs.volume \
    metadata-service-data.volume \
    postgres-data.volume \
    step-ca-db.volume \
    step-ca-home.volume \
    step-root-ca.volume \
    tokensmith.volume \
; do
	if [ -f "/etc/containers/systemd/${unit}" ]; then
		found="${found} ${unit}"
	fi
done
if [ -n "${found}" ]; then
	echo 'ERROR: These files in /etc/containers/systemd would override the quadlets'
	echo '       that this package installs:'
	echo
	for unit in ${found}; do
		echo "         /etc/containers/systemd/${unit}"
	done
	echo
	echo '       If they are left over from an older OpenCHAMI release, see the'
	echo '       following for a guide on migrating to this release:'
	echo
	echo '       https://openchami.org/docs/guides/fabrica-migration'
	echo
	echo '       If they are your own copies, move them out of that directory and'
	echo '       upgrade again. To keep a local change, put only the changed'
	echo '       settings in a drop-in, which this check ignores. For example:'
	echo
	echo '         /etc/containers/systemd/haproxy.container.d/50-local.conf'
	exit 1
fi

%post
# reload systemd so new units are seen
systemctl daemon-reload
# bootstrap
systemctl stop firewalld
/usr/libexec/openchami/bootstrap_openchami.sh

%postun
# reload systemd on uninstall
systemctl daemon-reload
