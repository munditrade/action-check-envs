'''
Check if ENVs in deploy are in Vault Engine for backen-monorepo
'''
import os
import sys
import hvac
import yaml


def place(service, environment):
    '''
    Where the secrets of a service live. Production is in KV v2, mount apps-prd
    '''
    if environment == 'prd':
        return f'apps-prd/{rootEngine}/{service}'
    return f'{rootEngine}/{service}/{environment}'


def read_keys(service, environment):
    '''
    Names of the secrets of a service, never their values
    '''
    if environment == 'prd':
        try:
            secret = client.secrets.kv.v2.read_secret_version(
                path=f'{rootEngine}/{service}', mount_point='apps-prd')
        except hvac.exceptions.InvalidPath:
            print(f':: {place(service, environment)} does not exist in Vault')
            return set()
        return set(secret['data']['data'])
    secret = client.secrets.kv.v1.read_secret(
        path=service + '/' + environment, mount_point=rootEngine)
    return set(secret['data'])


def promote():
    '''
    Check for promote workflow
    '''
    service = sys.argv[2]
    environment = sys.argv[3]
    all_secrets = read_keys(service, environment)
    file = f'deploy/{environment}/{service}.yaml'
    missing_secrets = []
    with open(file, "r", encoding="utf-8") as stream:
        try:
            for env in yaml.safe_load(stream)['env']:
                if 'secret' in env.keys():
                    if env['secret'] in all_secrets:
                        pass
                    else:
                        missing_secrets.append(
                            f"{place(service, environment)}/{env['secret']}")
        except yaml.YAMLError as exc:
            print(exc)
    if len(missing_secrets) > 0:
        print("::"*40)
        print(':: There are differences in Environment Variables and Vault Secrets')
        print(':: Missing Secrets')
        for item in missing_secrets:
            print(item)
        print("::"*40)
        sys.exit(1)

def envs():
    '''
    Check for env workflow
    '''
    changed_files = []
    for file_name in sys.argv[2:]:
        if file_name.startswith("deploy/"):
            changed_files.append(file_name)

    if client.is_authenticated():
        missing_secrets = []
        for file in changed_files:
            splitted = file.split('/')
            environment = splitted[1]
            service = splitted[2].split('.')[0]
            all_secrets = read_keys(service, environment)
            with open(file, "r", encoding="utf-8") as stream:
                try:
                    for env in yaml.safe_load(stream)['env']:
                        if 'secret' in env.keys():
                            if env['secret'] in all_secrets:
                                pass
                            else:
                                missing_secrets.append(
                                    f"{place(service, environment)}/{env['secret']}")
                except yaml.YAMLError as exc:
                    print(exc)
        if len(missing_secrets) > 0:
            print("::"*40)
            print(':: There are differences in Environment Variables and Vault Secrets')
            print(':: Missing Secrets')
            for item in missing_secrets:
                print(item)
            print("::"*40)
            sys.exit(1)
    else:
        print("::"*40)
        print(":: Error in Vault authentication")
        print("::"*40)
        sys.exit(1)


vault_url = os.environ['ADDR']
client = hvac.Client(url=vault_url)
client.token = os.environ['TOKEN']
rootEngine = os.environ['ROOT_ENGINE']
if sys.argv[1] == 'env':
    envs()
elif sys.argv[1] == 'promote':
    promote()
else:
    print("::Wrong Workflow Name (not \'env\' neither \'promote\')")
